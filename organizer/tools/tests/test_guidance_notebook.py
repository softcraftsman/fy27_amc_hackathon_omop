"""Execute the published learner cells with local fictional inputs, never Fabric."""

import ast
import os
import re
import shutil
import sys
import unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
from uuid import UUID, uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_omop_spark as spark_tests
import pyspark
from omop_spark import MANAGED_TABLES
from omop_workshop import CANDIDATES, classify_screening, screening_fixture, stable_id
from pyspark.sql import SparkSession, functions as F


ROOT = Path(__file__).resolve().parents[3]
PAGE = ROOT / "organizer" / "omop-lab-reference-preparation.md"
CELLS = re.findall(r"^```python\r?\n(.*?)^```", PAGE.read_text(encoding="utf-8"),
                   re.MULTILINE | re.DOTALL)
AS_OF = date(2026, 10, 1)


def cell(start):
    matches = [source for source in CELLS if source.startswith(start)]
    if len(matches) != 1:
        raise AssertionError(f"Expected one published cell starting {start!r}")
    return compile(matches[0], str(PAGE), "exec")


def lesson_cells(name):
    page = ROOT / "hackathon_guidance" / name
    sources = re.findall(
        r"^```python\r?\n(.*?)^```", page.read_text(encoding="utf-8"),
        re.MULTILINE | re.DOTALL,
    )
    return [
        compile(source, f"{page}:cell-{number}", "exec")
        for number, source in enumerate(sources, 1)
    ]


class MetadataFrame:
    """Only the driver metadata operations used by the publication gate."""

    def __init__(self, rows):
        self.rows = rows

    def select(self, *columns):
        return MetadataFrame([{key: row[key] for key in columns} for row in self.rows])

    def orderBy(self, descending):
        return MetadataFrame(sorted(self.rows, key=lambda row: row[descending],
                                    reverse=True))

    def limit(self, number):
        return MetadataFrame(self.rows[:number])

    def collect(self):
        return self.rows

    def first(self):
        return self.rows[0] if self.rows else None


class PublicationIO:
    def __init__(self):
        self.required = {
            (schema, table) for schema, tables in MANAGED_TABLES.items() for table in tables
            if (schema, table) not in {("ops", "publication_state"), ("ops", "output_inventory")}
        }
        self.commits = {key: (7, "fictional-run") for key in self.required}
        self.commits.update({
            ("ops", "publication_state"): (2, None),
            ("ops", "output_inventory"): (3, "fictional-run"),
        })
        self.states = [
            {"run_id": "older-run", "sequence": 1, "state": "COMPLETE",
             "etl_version": "omop-workshop-v1"},
            {"run_id": "fictional-run", "sequence": 2, "state": "COMPLETE",
             "etl_version": "omop-workshop-v1"},
        ]
        self.inventory = [
            {"schema_name": schema, "table_name": table, "row_count": 0,
             "delta_version": 7, "run_id": "fictional-run"}
            for schema, table in sorted(self.required)
        ]
        self.reads = []
        self.spark = SimpleNamespace(sql=self.sql, read=self)
        self.history_hook = None

    @staticmethod
    def key(path):
        return tuple(path.split("/")[-2:])

    def sql(self, statement):
        key = self.key(statement.removeprefix("DESCRIBE HISTORY delta.`").removesuffix("`"))
        if self.history_hook:
            self.history_hook(key)
        version, metadata = self.commits[key]
        return MetadataFrame([{"version": version, "userMetadata": metadata}])

    def format(self, value):
        assert value == "delta"
        return self

    def option(self, name, value):
        assert name == "versionAsOf"
        self.version = value
        return self

    def load(self, path):
        key = self.key(path)
        self.reads.append((key, self.version))
        assert self.version == self.commits[key][0]
        rows = self.states if key == ("ops", "publication_state") else self.inventory
        return MetadataFrame(rows)

    def execute(self):
        context = {
            "spark": self.spark, "F": SimpleNamespace(desc=lambda value: value),
            "source_tables_uri": "abfss://fictional-source/Tables",
        }
        exec(cell("managed = {"), context)
        return context


class GuidanceGateTests(unittest.TestCase):
    def test_core_lesson_python_cells_compile(self):
        for name in (
            "03_lab1_omop_notebook.md",
            "04_lab2_omop_analytical_tables.md",
            "05_lab3_omop_notebook_charts.md",
            "06_lab4_omop_data_agent.md",
            "07_open_hack_kickoff.md",
        ):
            page = ROOT / "hackathon_guidance" / name
            cells = re.findall(
                r"^```python\r?\n(.*?)^```", page.read_text(encoding="utf-8"),
                re.MULTILINE | re.DOTALL,
            )
            for number, source in enumerate(cells, 1):
                with self.subTest(page=name, cell=number):
                    compile(source, f"{page}:cell-{number}", "exec")

    def learner_guard_context(self, changes=None):
        page = ROOT / "hackathon_guidance" / "04_lab2_omop_analytical_tables.md"
        source = re.findall(
            r"^```python\r?\n(.*?)^```", page.read_text(encoding="utf-8"),
            re.MULTILINE | re.DOTALL,
        )[0]
        guard = next(
            node for node in ast.parse(source).body
            if isinstance(node, ast.FunctionDef) and node.name == "check_lab_target"
        )
        runtime = {
            "defaultLakehouseName": "OMOP_Learning_Lakehouse",
            "currentWorkspaceId": "fictional-assigned-workspace",
            "defaultLakehouseWorkspaceId": "fictional-assigned-workspace",
            "currentWorkspaceName": "fw-amc-fabric-lab-participant-101",
            **(changes or {}),
        }
        context = {
            "re": re,
            "notebookutils": SimpleNamespace(runtime=SimpleNamespace(context=runtime)),
            "spark": Mock(),
        }
        module = ast.fix_missing_locations(ast.Module(body=[guard], type_ignores=[]))
        exec(compile(module, str(page), "exec"), context)
        return context

    def test_learner_guard_requires_assigned_workspace_and_local_lakehouse(self):
        self.learner_guard_context()["check_lab_target"]()
        for changes in (
            {"currentWorkspaceName": "My workspace"},
            {"currentWorkspaceName": "HDAA-DataEngineering"},
            {"currentWorkspaceName": "fw-amc-fabric-lab-demo-01"},
            {"currentWorkspaceName": "fw-amc-fabric-lab-participant-101-copy"},
            {"defaultLakehouseName": "OMOPLakehouse"},
            {"defaultLakehouseWorkspaceId": "fictional-other-workspace"},
            {"currentWorkspaceId": ""},
        ):
            with self.subTest(changes=changes):
                with self.assertRaises(AssertionError):
                    self.learner_guard_context(changes)["check_lab_target"]()

    def test_learner_write_checks_workspace_before_spark_writes(self):
        context = self.learner_guard_context({"currentWorkspaceName": "My workspace"})
        with self.assertRaisesRegex(AssertionError, "assigned participant workspace"):
            exec(lesson_cells("04_lab2_omop_analytical_tables.md")[1], context)
        context["spark"].assert_not_called()
        self.assertEqual(context["spark"].mock_calls, [])

    def test_every_published_python_cell_compiles(self):
        self.assertGreater(len(CELLS), 5)
        for number, source in enumerate(CELLS, 1):
            with self.subTest(cell=number):
                compile(source, f"{PAGE}:cell-{number}", "exec")

    def guard_context(self):
        workspace, source_id, team_id = (str(UUID(int=value)) for value in (1, 2, 3))
        endpoint = "onelake.example.invalid"
        runtime = {
            "defaultLakehouseWorkspaceId": workspace,
            "defaultLakehouseId": team_id,
            "defaultLakehouseName": "TeamLakehouse",
            "defaultLakehouseWorkspaceName": "Team Workspace",
        }
        return {
            "environment": "test", "team_target_confirmed": True,
            "source_tables_uri": f"abfss://{workspace}@{endpoint}/{source_id}/Tables",
            "team_tables_uri": f"abfss://{workspace}@{endpoint}/{team_id}/Tables",
            "notebookutils": SimpleNamespace(
                conf=SimpleNamespace(get=lambda _: endpoint),
                runtime=SimpleNamespace(context=runtime)),
            "spark": SimpleNamespace(conf=Mock()),
        }

    def test_guard_accepts_only_confirmed_team_default(self):
        context = self.guard_context()
        exec(cell("import re\n"), context)
        self.assertEqual(context["target_namespace"], "`Team Workspace`.`TeamLakehouse`.`lab`")
        for failure in ("shared_identity", "shared_name", "wrong_default", "production",
                        "unconfirmed", "mixed_uri", "query_string"):
            with self.subTest(failure=failure):
                context = self.guard_context()
                runtime = context["notebookutils"].runtime.context
                if failure == "shared_identity":
                    context["team_tables_uri"] = context["source_tables_uri"]
                    runtime["defaultLakehouseId"] = context["source_tables_uri"].split("/")[-2]
                elif failure == "shared_name":
                    runtime["defaultLakehouseName"] = "GoldLakehouse"
                elif failure == "wrong_default":
                    runtime["defaultLakehouseId"] = str(UUID(int=4))
                elif failure == "production":
                    context["environment"] = "prod"
                elif failure == "unconfirmed":
                    context["team_target_confirmed"] = False
                elif failure == "mixed_uri":
                    context["team_tables_uri"] = context["team_tables_uri"].replace(
                        runtime["defaultLakehouseId"], "TeamLakehouse")
                else:
                    context["source_tables_uri"] += "?signature=not-a-real-secret"
                with self.assertRaises((AssertionError, ValueError)):
                    exec(cell("import re\n"), context)
                context["spark"].conf.set.assert_not_called()

    def test_gate_matches_runtime_inventory_and_pins_reads_including_empty_outputs(self):
        io = PublicationIO()
        context = io.execute()
        self.assertEqual(context["required"], io.required)
        self.assertEqual(context["publication"]["versions"], {
            key: 7 for key in io.required})
        context["source"]("fixture", "person")
        self.assertEqual(io.reads[-1], (("fixture", "person"), 7))
        self.assertTrue(all(count == 0 for count in context["publication"]["counts"].values()))
        io.commits[("fixture", "person")] = (8, "fictional-run")
        with self.assertRaisesRegex(AssertionError, "version or commit lineage"):
            context["assert_source_unchanged"]()

    def test_gate_rejects_incomplete_stale_ambiguous_or_malformed_publication(self):
        cases = {
            "in_progress": lambda io: io.states[-1].update(state="IN_PROGRESS"),
            "failed": lambda io: io.states[-1].update(state="FAILED"),
            "wrong_contract": lambda io: io.states[-1].update(etl_version="changed"),
            "empty_state": lambda io: io.states.clear(),
            "ambiguous": lambda io: io.states.append(dict(io.states[-1])),
            "stale_inventory": lambda io: io.commits.update({
                ("ops", "output_inventory"): (3, "older-run")}),
            "empty_inventory": lambda io: io.inventory.clear(),
            "missing_output": lambda io: io.inventory.pop(),
            "duplicate_output": lambda io: io.inventory.append(dict(io.inventory[0])),
            "extra_output": lambda io: io.inventory.append({
                **io.inventory[0], "table_name": "unexpected"}),
            "wrong_run": lambda io: io.inventory[0].update(run_id="older-run"),
            "missing_version": lambda io: io.inventory[0].update(delta_version=None),
            "missing_count": lambda io: io.inventory[0].update(row_count=None),
            "invalid_count": lambda io: io.inventory[0].update(row_count=-1),
            "changed_version": lambda io: io.commits.update({
                ("fixture", "person"): (8, "fictional-run")}),
            "changed_lineage": lambda io: io.commits.update({
                ("fixture", "person"): (7, "older-run")}),
        }
        for name, mutate in cases.items():
            with self.subTest(failure=name):
                io = PublicationIO()
                mutate(io)
                with self.assertRaises(AssertionError):
                    io.execute()

    def test_gate_detects_concurrent_state_change_during_scan(self):
        io = PublicationIO()
        visits = []

        def mutate(key):
            if key == ("ops", "publication_state"):
                visits.append(key)
                if len(visits) == 2:
                    io.commits[key] = (3, None)

        io.history_hook = mutate
        with self.assertRaisesRegex(AssertionError, "Source changed"):
            io.execute()

    def write_context(self):
        return {
            "handoff_ready": True, "guard_target": Mock(),
            "assert_source_unchanged": Mock(), "spark": Mock(),
            "notebookutils": SimpleNamespace(fs=SimpleNamespace(exists=Mock(return_value=False))),
            "outputs": {"dim_person": Mock()}, "target_namespace": "`team`.`lakehouse`.`lab`",
            "team_tables_uri": "abfss://fictional-team/Tables",
            "quoted": lambda value: f"`{value}`",
        }

    def test_write_refuses_existing_tables_paths_and_source_changes_without_handoff(self):
        for failure in ("table", "path", "source", "target"):
            with self.subTest(failure=failure):
                context = self.write_context()
                context["spark"].catalog.tableExists.return_value = failure == "table"
                context["notebookutils"].fs.exists.return_value = failure == "path"
                if failure in {"source", "target"}:
                    key = "guard_target" if failure == "target" else "assert_source_unchanged"
                    context[key].side_effect = AssertionError("changed")
                with self.assertRaises(AssertionError):
                    exec(cell("handoff_ready = False\nguard_target()"), context)
                self.assertFalse(context["handoff_ready"])
                context["outputs"]["dim_person"].write.format.assert_not_called()


class GuidanceSparkTests(unittest.TestCase):
    # Reuse only the Windows-safe SQL VALUES conversion, not the shared scratch setup.
    frame = spark_tests.SparkHelpersTests.frame

    @classmethod
    def setUpClass(cls):
        cls.scratch = Path.cwd() / ".workspace" / (
            f"guidance-notebook-tests-{os.getpid()}-{uuid4().hex}"
        )
        cls.scratch.mkdir(parents=True)
        cls.environment = patch.dict(os.environ, {
            "PYSPARK_PYTHON": sys.executable,
            "SPARK_LOCAL_IP": "127.0.0.1",
            "SPARK_HOME": str(Path(pyspark.__file__).resolve().parent),
            "SPARK_LOCAL_DIRS": str(cls.scratch),
            "TEMP": str(cls.scratch), "TMP": str(cls.scratch),
        })
        cls.environment.start()
        cls.addClassCleanup(cls.environment.stop)
        cls.addClassCleanup(lambda: shutil.rmtree(cls.scratch, ignore_errors=True))
        cls.spark = (
            SparkSession.builder.master("local[1]").appName("guidance-notebook-tests")
            .config("spark.ui.enabled", "false")
            .config("spark.sql.shuffle.partitions", "1")
            .config("spark.default.parallelism", "1")
            .config("spark.sql.warehouse.dir", (cls.scratch / "warehouse").as_uri())
            .config("spark.driver.bindAddress", "127.0.0.1")
            .getOrCreate()
        )
        cls.spark.sparkContext.setLogLevel("ERROR")
        cls.addClassCleanup(cls.spark.stop)

    def setUp(self):
        self.context = {"spark": self.spark, "F": F, "date": date,
                        "assert_source_unchanged": Mock()}
        patients, events = screening_fixture()
        people, assessments = [], []
        for patient in patients:
            identifier = stable_id("fixture.person", patient["patient_id"])
            people.append((identifier, patient["patient_id"], patient["birthdate"].year))
            matching = [event for event in events if event["patient_id"] == patient["patient_id"]]
            classification, reason = classify_screening(patient, matching)
            assessments.append((identifier, AS_OF, classification, reason, "fictional_fit_v1"))
        self.sources = {
            ("fixture", "person"): self.frame(
                people, "person_id long,person_source_value string,year_of_birth int"),
            ("fixture", "screening_assessment"): self.frame(
                assessments, "person_id long,assessment_date date,classification string,"
                "reason string,provenance string"),
        }
        # A fabricated register deliberately uses varying counts and a different date.
        contract = [
            ("track", "int"), ("candidate", "string"), ("population", "bigint"),
            ("concept_count", "bigint"), ("person_count", "bigint"), ("event_count", "bigint"),
            ("inpatient_visit_count", "bigint"), ("first_evidence", "date"),
            ("last_evidence", "date"), ("readiness", "string"), ("reason", "string"),
            ("assessment_date", "date"), ("eligibility_count", "bigint"),
            ("exclusion_count", "bigint"), ("unknown_eligibility_count", "bigint"),
            ("count_basis", "string"), ("prohibited_claims", "string"),
            ("definition_version", "string"), ("reference_check_version", "string"),
            ("permissible_demo", "string"), ("missing_evidence", "string"), ("dependency", "string"),
        ]
        rows = [
            (track, candidate, 117, index + 1, index + 2, index * 3, index,
             date(2020, 1, 1), date(2024, 1, 1), "supported", "fictional evidence only",
             date(2025, 1, 1), None, None, None, "not assessed", "no clinical claims",
             "fictional-definition", "fictional-reference", "recorded evidence",
             "complete history", "organizer review")
            for index, (track, candidate, _) in enumerate(CANDIDATES)
        ]
        readiness = self.frame(rows, ",".join(f"{name} {kind}" for name, kind in contract))
        self.sources[("workshop", "candidate_readiness")] = readiness
        self.context.update(source=lambda schema, table: self.sources[(schema, table)],
                            readiness_source=readiness)

    def run_visit_lesson(self, people, visits):
        tables = {
            "cdm.person": self.frame(people, "person_id long,year_of_birth int"),
            "cdm.visit_occurrence": self.frame(
                visits, "visit_occurrence_id long,person_id long,visit_source_value string"
            ),
        }
        context = {
            "spark": SimpleNamespace(table=lambda name: tables[name]),
            "display": Mock(), "print": Mock(),
        }
        page = ROOT / "hackathon_guidance" / "03_lab1_omop_notebook.md"
        cells = re.findall(
            r"^```python\r?\n(.*?)^```", page.read_text(encoding="utf-8"),
            re.MULTILINE | re.DOTALL,
        )
        for source in cells[1:]:
            exec(compile(source, str(page), "exec"), context)
        return context

    def test_visit_lesson_uses_all_people_and_preserves_unknown_visit_types(self):
        context = self.run_visit_lesson(
            [(1, 1980), (2, 1990), (3, 2000)],
            [(10, 1, "outpatient"), (11, 1, "outpatient"), (12, 2, None)],
        )
        self.assertEqual(context["total_people"], 3)
        self.assertEqual(context["people_with_visits"], 2)
        self.assertEqual(context["recorded_visits"], 3)
        self.assertEqual(context["visits_per_person"], 1.0)
        grouped = context["display"].call_args.args[0].collect()
        self.assertEqual(
            {row["visit_source_value"]: row["recorded_visits"] for row in grouped},
            {None: 1, "outpatient": 2},
        )

    def test_visit_lesson_handles_empty_population_and_no_recorded_visits(self):
        for people in ([], [(1, 1980)]):
            with self.subTest(people=len(people)):
                context = self.run_visit_lesson(people, [])
                self.assertEqual(context["recorded_visits"], 0)
                self.assertEqual(context["people_with_visits"], 0)
                self.assertEqual(context["visits_per_person"], 0.0 if people else None)

    def test_visit_lesson_rejects_invalid_keys_before_reporting(self):
        cases = [
            ([(1, 1980), (1, 1990)], [(10, 1, "outpatient")], "Duplicate person key"),
            ([(None, 1980)], [], "Missing person key"),
            ([(1, 1980)], [(10, 1, None), (10, 1, None)], "Duplicate visit key"),
            ([(1, 1980)], [(10, None, None)], "Missing visit key"),
            ([(1, 1980)], [(10, 2, None)], "Unmatched visit person"),
        ]
        for people, visits, message in cases:
            with self.subTest(message=message):
                with self.assertRaisesRegex(AssertionError, message):
                    self.run_visit_lesson(people, visits)

    def run_summary_lesson(self, people, visits):
        context = self.run_visit_lesson(people, visits)
        source_spark = context["spark"]
        saved, writes = {}, []
        owner = self

        class MemoryWriter:
            def __init__(self, frame):
                self.frame = frame

            def format(self, value):
                owner.assertEqual(value, "delta")
                return self

            def mode(self, value):
                owner.assertEqual(value, "overwrite")
                return self

            def saveAsTable(self, target):
                owner.assertIn(target, {"lab.population_summary", "lab.visits_by_type"})
                writes.append(target)
                # Preserve JVM timestamp instants instead of reinterpreting
                # Python's timezone-naive readback in the SQL session timezone.
                saved[target] = self.frame.localCheckpoint(eager=True)

        runtime = {
            "defaultLakehouseName": "OMOP_Learning_Lakehouse",
            "currentWorkspaceId": "fictional-assigned-workspace",
            "defaultLakehouseWorkspaceId": "fictional-assigned-workspace",
            "currentWorkspaceName": "fw-amc-fabric-lab-participant-101",
        }
        sql = Mock(side_effect=lambda statement: (
            SimpleNamespace(first=lambda: SimpleNamespace(format="delta"))
            if statement.startswith("DESCRIBE DETAIL") else None
        ))
        context.update(
            spark=SimpleNamespace(
                table=lambda name: saved[name] if name.startswith("lab.")
                else source_spark.table(name),
                createDataFrame=self.frame,
                conf=self.spark.conf,
                sql=sql,
                catalog=SimpleNamespace(
                    tableExists=lambda name: name in saved,
                    getTable=lambda name: SimpleNamespace(tableType="MANAGED"),
                ),
            ),
            notebookutils=SimpleNamespace(runtime=SimpleNamespace(context=runtime)),
        )
        with patch.object(type(source_spark.table("cdm.person")), "write",
                          new=property(lambda frame: MemoryWriter(frame))):
            for source in lesson_cells("04_lab2_omop_analytical_tables.md"):
                exec(source, context)
        self.assertEqual(writes, ["lab.population_summary", "lab.visits_by_type"])
        return context, saved, writes

    def run_chart_lesson(self, saved):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        context = {
            "spark": SimpleNamespace(table=lambda name: saved[name]),
            "print": Mock(),
        }
        with patch.object(plt, "show"):
            for source in lesson_cells("05_lab3_omop_notebook_charts.md"):
                exec(source, context)
        figure = context["fig"]
        self.addCleanup(plt.close, figure)
        return context

    def test_summary_and_chart_lessons_preserve_unknowns_and_empty_inputs(self):
        cases = [
            (
                [(1, 1980), (2, 1990), (3, 2000)],
                [(10, 1, "outpatient"), (11, 1, "outpatient"),
                 (12, 2, None), (13, 2, "")],
            ),
            ([], []),
            ([(1, 1980)], []),
        ]
        for people, visits in cases:
            with self.subTest(people=len(people), visits=len(visits)):
                context, saved, _ = self.run_summary_lesson(people, visits)
                population = saved["lab.population_summary"].first()
                self.assertEqual(population.total_people, len(people))
                self.assertEqual(population.recorded_visits, len(visits))
                self.assertEqual(
                    population.visits_per_person,
                    len(visits) / len(people) if people else None,
                )
                self.assertEqual(population.analysis_run_id, context["analysis_run_id"])
                types = saved["lab.visits_by_type"].collect()
                self.assertEqual(sum(row.recorded_visits for row in types), len(visits))
                self.assertTrue(all(
                    row.analysis_run_id == population.analysis_run_id
                    and row.generated_at_utc == population.generated_at_utc
                    for row in types
                ))
                chart = self.run_chart_lesson(saved)
                if visits:
                    self.assertEqual(
                        {row.visit_source_value: row.recorded_visits for row in types},
                        {"outpatient": 2, None: 1, "": 1},
                    )
                    labels = {
                        label.get_text() for label in chart["axes"][1].get_xticklabels()
                    }
                    self.assertEqual(
                        labels, {"Raw: outpatient", "Unknown (null)", "Empty string (recorded)"}
                    )
                    self.assertEqual(
                        sum(bar.get_height() for bar in chart["axes"][1].patches), 4
                    )
                else:
                    self.assertEqual(chart["type_rows"], [])
                    self.assertIn("No recorded visits", chart["axes"][1].texts[0].get_text())
                    if not people:
                        self.assertIn("undefined", chart["axes"][0].texts[0].get_text())

    def test_summary_write_rejects_wrong_default_and_external_target(self):
        context, _, writes = self.run_summary_lesson(
            [(1, 1980)], [(10, 1, "outpatient")]
        )
        write_cell = lesson_cells("04_lab2_omop_analytical_tables.md")[1]
        writes.clear()
        context["spark"].sql.reset_mock()
        runtime = context["notebookutils"].runtime.context
        runtime["defaultLakehouseName"] = "OMOPLakehouse"
        with self.assertRaisesRegex(AssertionError, "Wrong default lakehouse"):
            exec(write_cell, context)
        context["spark"].sql.assert_not_called()
        self.assertEqual(writes, [])

        runtime["defaultLakehouseName"] = "OMOP_Learning_Lakehouse"
        context["spark"].catalog.getTable = lambda name: SimpleNamespace(tableType="EXTERNAL")
        with self.assertRaisesRegex(AssertionError, "Not a local managed table"):
            exec(write_cell, context)
        self.assertEqual(writes, [])

    def test_chart_input_checks_reject_mixed_runs_duplicates_and_wrong_totals(self):
        _, saved, _ = self.run_summary_lesson(
            [(1, 1980)], [(10, 1, "outpatient"), (11, 1, None)]
        )
        original = dict(saved)
        check_cell = lesson_cells("05_lab3_omop_notebook_charts.md")[0]
        for failure in ("mixed_run", "duplicate_type", "wrong_total", "wrong_ratio"):
            with self.subTest(failure=failure):
                saved = dict(original)
                if failure == "mixed_run":
                    saved["lab.visits_by_type"] = saved["lab.visits_by_type"].withColumn(
                        "analysis_run_id", F.lit("other-fictional-run")
                    )
                elif failure == "duplicate_type":
                    saved["lab.visits_by_type"] = saved["lab.visits_by_type"].unionByName(
                        saved["lab.visits_by_type"]
                    )
                elif failure == "wrong_total":
                    saved["lab.visits_by_type"] = saved["lab.visits_by_type"].withColumn(
                        "recorded_visits", F.col("recorded_visits") + 1
                    )
                else:
                    saved["lab.population_summary"] = saved["lab.population_summary"].withColumn(
                        "visits_per_person", F.lit(0.0)
                    )
                context = {
                    "spark": SimpleNamespace(table=lambda name: saved[name]),
                    "print": Mock(),
                }
                with self.assertRaises(AssertionError):
                    exec(check_cell, context)

    def tearDown(self):
        self.spark.catalog.clearCache()

    def transform(self):
        # Only input conversion is adapted; all published Spark expressions run verbatim.
        with patch.object(self.spark, "createDataFrame", side_effect=self.frame):
            exec(cell("readiness_contract = ["), self.context)

    def validate(self):
        exec(cell("handoff_ready = False\n\ndef require_unique"), self.context)

    def test_actual_projections_validate_exact_contract_and_forty_percent(self):
        self.transform()
        self.validate()
        expected = {
            "dim_person": [("person_id", "bigint"), ("person_label", "string"),
                           ("year_of_birth", "int")],
            "dim_classification": [("classification", "string"), ("classification_label", "string"),
                                   ("display_order", "int"), ("is_assessable", "boolean")],
            "fact_fit_assessment": [("person_id", "bigint"), ("assessment_date", "date"),
                                    ("classification", "string"), ("reason", "string"),
                                    ("provenance", "string")],
            "candidate_readiness": self.context["readiness_contract"],
        }
        for name, contract in expected.items():
            with self.subTest(table=name):
                self.assertEqual(self.context["schema_contract"](self.context[name]), contract)
        self.assertEqual(self.context["fixture_counts"],
                         {"up_to_date": 3, "potential_gap": 2, "unknown": 3, "not_eligible": 2})
        self.assertEqual(self.context["gap_count"] / self.context["assessable"], 0.4)
        fact = self.context["fact_fit_assessment"]
        self.assertEqual({row.provenance for row in fact.select("provenance").collect()},
                         {"fictional_fixture"})
        register = self.context["candidate_readiness"]
        self.assertEqual(register.count(), 26)
        self.assertIs(register, self.context["readiness_source"])
        self.assertEqual(register.filter("candidate = 't2d'").first().person_count, 5)
        self.context["assert_source_unchanged"].assert_called()

    def test_transform_rejects_changed_register_schema_or_fixture_lineage(self):
        original = dict(self.sources)
        for failure in ("schema", "lineage", "null_lineage"):
            with self.subTest(failure=failure):
                self.sources = dict(original)
                if failure == "schema":
                    self.context["readiness_source"] = original[
                        ("workshop", "candidate_readiness")].drop("reason")
                else:
                    self.context["readiness_source"] = original[
                        ("workshop", "candidate_readiness")]
                    self.sources[("fixture", "screening_assessment")] = original[
                        ("fixture", "screening_assessment")].withColumn(
                            "provenance", F.lit(None if failure == "null_lineage" else "changed"))
                with self.assertRaises(AssertionError):
                    self.transform()

    def test_write_cell_checks_team_storage_and_reads_back_all_four_outputs(self):
        self.transform()
        self.validate()
        written, options = {}, {}

        class MemoryWriter:
            def __init__(self, frame):
                self.frame = frame
                self.options = {}

            def format(self, value):
                self_format.assertEqual(value, "delta")
                return self

            def mode(self, value):
                self_format.assertEqual(value, "errorifexists")
                return self

            def option(self, name, value):
                self.options[name] = value
                return self

            def saveAsTable(self, name):
                written[name] = self.frame
                options[name] = self.options

        self_format = self
        fake_spark = SimpleNamespace(
            sql=Mock(), catalog=SimpleNamespace(tableExists=Mock(return_value=False)),
            table=lambda name: written[name])
        self.context.update(
            spark=fake_spark, guard_target=Mock(), target_namespace="`team`.`lakehouse`.`lab`",
            team_tables_uri="abfss://fictional-team/Tables",
            notebookutils=SimpleNamespace(fs=SimpleNamespace(exists=Mock(return_value=False))),
            quoted=lambda name: f"`{name}`", publication={"run_id": "fictional-run"})
        with patch.object(type(self.context["dim_person"]), "write",
                          new=property(lambda frame: MemoryWriter(frame))):
            exec(cell("handoff_ready = False\nguard_target()"), self.context)
        self.assertTrue(self.context["handoff_ready"])
        self.assertEqual(len(written), 4)
        for name in self.context["outputs"]:
            qualified = f"`team`.`lakehouse`.`lab`.`{name}`"
            self.assertEqual(options[qualified], {
                "path": f"abfss://fictional-team/Tables/lab/{name}",
                "userMetadata": "lab1:fictional-run"})
        self.assertEqual(self.context["guard_target"].call_count, 5)

    def test_actual_synthea_exploration_accepts_supported_non_t2d_and_rejects_missing_support(self):
        candidate = "hypertension"
        selected = self.frame(
            [(1, candidate, 901, AS_OF), (1, candidate, 902, AS_OF)],
            "track int,candidate string,person_id long,assessment_date date")
        selection = self.frame(
            [(candidate, AS_OF, "proposed_pending_organizer_review")],
            "candidate string,assessment_date date,selection_status string")
        readiness = self.context["readiness_source"].withColumn(
            "assessment_date", F.lit(AS_OF))
        self.sources.update({
            ("workshop", "candidate_readiness"): readiness,
            ("workshop", "scenario_selection"): selection,
            ("workshop", "selected_cohort"): selected,
            ("workshop", "selected_cohort_utilization"): self.frame(
                [(2024, "inpatient", 1, 2)],
                "calendar_year int,visit_source_value string,"
                "people_with_recorded_visit long,recorded_visits long"),
            ("workshop", "selected_cohort_lab_coverage"): self.frame(
                [], "unit_source_value string,people_with_recorded_hba1c long,"
                "recorded_hba1c_events long,numeric_result_rows long"),
            ("workshop", "candidate_evidence_inventory"): self.frame(
                [(1, candidate)], "track int,candidate string"),
        })
        exploration = cell('readiness_source = source("workshop", "candidate_readiness")')
        # printSchema is retained in the learner cell; avoid verbose test output.
        with patch.object(type(selected), "printSchema"):
            exec(exploration, self.context)
            self.assertEqual(self.context["exploration_checks"], {
                "selected_people": 2, "utilization_groups": 1,
                "hba1c_unit_groups": 0, "selected_evidence_groups": 1})
            for failure in ("unavailable", "empty_selected", "wrong_track",
                            "null_track", "null_review_status"):
                with self.subTest(failure=failure):
                    self.sources[("workshop", "candidate_readiness")] = readiness
                    self.sources[("workshop", "selected_cohort")] = selected
                    self.sources[("workshop", "scenario_selection")] = selection
                    if failure == "unavailable":
                        self.sources[("workshop", "candidate_readiness")] = readiness.withColumn(
                            "readiness", F.lit("unavailable"))
                    elif failure == "empty_selected":
                        self.sources[("workshop", "selected_cohort")] = selected.limit(0)
                    elif failure in {"wrong_track", "null_track"}:
                        self.sources[("workshop", "selected_cohort")] = selected.withColumn(
                            "track", F.lit(2 if failure == "wrong_track" else None))
                    else:
                        self.sources[("workshop", "scenario_selection")] = selection.withColumn(
                            "selection_status", F.lit(None).cast("string"))
                    with self.assertRaises(AssertionError):
                        exec(exploration, self.context)

    def test_validation_rejects_broken_keys_dates_categories_and_register_copy(self):
        self.transform()
        original = {name: self.context[name] for name in self.context["outputs"]}
        mutations = {
            "duplicate_person": ("dim_person", lambda df: df.withColumn("person_id", F.lit(1))),
            "null_person": ("dim_person", lambda df: df.withColumn("person_id", F.lit(None))),
            "orphan_person": ("fact_fit_assessment", lambda df: df.withColumn(
                "person_id", F.col("person_id") + 1)),
            "wrong_date": ("fact_fit_assessment", lambda df: df.withColumn(
                "assessment_date", F.lit(date(2026, 10, 2)))),
            "wrong_provenance": ("fact_fit_assessment", lambda df: df.withColumn(
                "provenance", F.lit("fictional_fit_v1"))),
            "unknown_class": ("fact_fit_assessment", lambda df: df.withColumn(
                "classification", F.lit("invented"))),
            "wrong_distribution": ("fact_fit_assessment", lambda df: df.withColumn(
                "classification", F.when(F.col("classification") == "unknown", "potential_gap")
                .otherwise(F.col("classification")))),
            "wrong_denominator": ("dim_classification", lambda df: df.withColumn(
                "is_assessable", F.lit(True))),
            "duplicate_register": ("candidate_readiness", lambda df: df.withColumn(
                "track", F.lit(1)).withColumn("candidate", F.lit("same"))),
            "missing_register_row": ("candidate_readiness", lambda df: df.limit(25)),
            "invented_eligibility": ("candidate_readiness", lambda df: df.withColumn(
                "eligibility_count", F.lit(0).cast("long"))),
            "changed_dynamic_count": ("candidate_readiness", lambda df: df.withColumn(
                "person_count", F.col("person_count") + 1)),
        }
        for failure, (name, mutate) in mutations.items():
            with self.subTest(failure=failure):
                self.context.update(original)
                self.context["handoff_ready"] = True
                self.context[name] = mutate(original[name])
                with self.assertRaises(AssertionError):
                    self.validate()
                self.assertFalse(self.context["handoff_ready"])


if __name__ == "__main__":
    unittest.main()
