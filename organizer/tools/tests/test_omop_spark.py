"""Run real local Spark transformations over fabricated, tiny vocabulary rows."""

import os
import shutil
import sys
import traceback
import unittest
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pyspark  # noqa: E402
from pyspark.sql import SparkSession, functions as F  # noqa: E402
from pyspark.sql.types import StructType  # noqa: E402
from omop_spark import (  # noqa: E402
    Workshop, active, canonical_system, key, standardize, terminology_map,
)
from omop_workshop import CANDIDATES, SCHEMAS, stable_id  # noqa: E402


AS_OF = date(2026, 10, 1)
START = date(2020, 1, 1)
END = date(2099, 12, 31)
CONCEPT_SCHEMA = (
    "concept_id long,vocabulary_id string,concept_code string,domain_id string,"
    "standard_concept string,valid_start_date date,valid_end_date date,invalid_reason string"
)
RELATIONSHIP_SCHEMA = (
    "concept_id_1 long,concept_id_2 long,relationship_id string,"
    "valid_start_date date,valid_end_date date,invalid_reason string"
)


class SparkHelpersTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scratch = Path.cwd() / ".workspace" / f"omop-spark-tests-{os.getpid()}"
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
            SparkSession.builder.master("local[1]").appName("synthetic-omop-tests")
            .config("spark.ui.enabled", "false")
            .config("spark.sql.shuffle.partitions", "1")
            .config("spark.default.parallelism", "1")
            .config("spark.sql.warehouse.dir", (cls.scratch / "warehouse").as_uri())
            .config("spark.driver.bindAddress", "127.0.0.1")
            .getOrCreate()
        )
        cls.spark.sparkContext.setLogLevel("ERROR")
        cls.addClassCleanup(cls.spark.stop)

    def frame(self, rows, schema):
        # SQL VALUES keeps fixtures JVM-local, avoiding Windows Python-worker
        # dependencies; the production Spark expressions still execute unchanged.
        fields = schema if isinstance(schema, StructType) else StructType.fromDDL(
            schema.replace("!", "")
        )
        rows = list(rows)
        if not rows:
            columns = ",".join(
                f"CAST(NULL AS {field.dataType.simpleString()}) AS `{field.name}`"
                for field in fields
            )
            return self.spark.sql(f"SELECT {columns} WHERE FALSE")
        literals = []
        for row in rows:
            cells = []
            for value, field in zip(row, fields):
                text = "NULL" if value is None else "'" + str(value).replace(
                    "\\", "\\\\"
                ).replace("'", "\\'") + "'"
                cells.append(f"CAST({text} AS {field.dataType.simpleString()})")
            literals.append("(" + ",".join(cells) + ")")
        names = ",".join(f"`{field.name}`" for field in fields)
        return self.spark.sql(f"SELECT * FROM VALUES {','.join(literals)} AS fixture({names})")

    @contextmanager
    def memory_workshop(self):
        workshop = Workshop.__new__(Workshop)
        workshop.spark = self.spark
        workshop.as_of = AS_OF
        workshop.metrics = []
        workshop.config = SimpleNamespace(omop_vocabulary_version="synthetic-vocabulary-test")
        written = {
            ("cdm", table): self.frame([], specification)
            for table, specification in SCHEMAS.items()
        }

        def capture_write(schema, table, frame, specification=None):
            if specification:
                frame = standardize(frame, specification)
            # Materialize only these fictional test rows at the storage boundary.
            # This mirrors a Delta reread without carrying growing query plans.
            result = self.frame([tuple(row) for row in frame.collect()], frame.schema)
            written[(schema, table)] = result
            return result

        with patch.object(workshop, "write", side_effect=capture_write), patch.object(
            workshop, "read", side_effect=lambda schema, table: written[(schema, table)]
        ):
            yield workshop, written

    def concept(self, identifier, system="SNOMED", code=None, domain="Condition",
                standard=None, start=START, end=END, invalid=None):
        return (identifier, system, code or f"synthetic-{identifier}", domain,
                standard, start, end, invalid)

    def mapping(self, concepts, relationships):
        return terminology_map(
            self.frame(concepts, CONCEPT_SCHEMA),
            self.frame(relationships, RELATIONSHIP_SCHEMA), AS_OF,
        )

    def test_code_system_separation_one_to_many_and_direct_standard_dedup(self):
        concepts = [
            self.concept(1, code="same-synthetic-code"),
            self.concept(2, system="LOINC", code="same-synthetic-code"),
            self.concept(101, standard="S"),
            self.concept(102, system="LOINC", domain="Measurement", standard="S"),
            self.concept(103, domain="Observation", standard="S"),
        ]
        relationships = [
            (1, 101, "Maps to", START, END, None),
            (1, 101, "Maps to", START, END, None),
            (1, 103, "Maps to", START, END, None),
            (2, 102, "Maps to", START, END, None),
            (101, 101, "Maps to", START, END, None),
        ]
        actual = [tuple(row) for row in self.mapping(concepts, relationships).collect()]
        self.assertEqual(set(actual), {
            ("SNOMED", "same-synthetic-code", 1, 101, "Condition"),
            ("SNOMED", "same-synthetic-code", 1, 103, "Observation"),
            ("LOINC", "same-synthetic-code", 2, 102, "Measurement"),
            ("SNOMED", "synthetic-101", 101, 101, "Condition"),
            ("LOINC", "synthetic-102", 102, 102, "Measurement"),
            ("SNOMED", "synthetic-103", 103, 103, "Observation"),
        })
        self.assertEqual(len(actual), len(set(actual)))

    def test_invalid_inactive_nonstandard_and_nonmapping_targets_excluded(self):
        concepts = [
            self.concept(1), self.concept(2, invalid="D"),
            self.concept(3, end=date(2026, 9, 30)),
            self.concept(4, start=date(2026, 10, 2)),
            self.concept(101, standard="S"),
            self.concept(102, standard="S", invalid="U"),
            self.concept(103, standard=None),
            self.concept(104, standard="S", end=date(2026, 9, 30)),
            self.concept(105, standard="S", start=date(2026, 10, 2)),
        ]
        relationships = [(source, 101, "Maps to", START, END, None)
                         for source in (1, 2, 3, 4)]
        relationships += [(1, target, "Maps to", START, END, None)
                          for target in (102, 103, 104, 105, 999)]
        relationships += [
            (1, 101, "Maps to", START, END, "D"),
            (1, 101, "Maps to", START, date(2026, 9, 30), None),
            (1, 101, "Maps to", date(2026, 10, 2), END, None),
            (1, 103, "Is a", START, END, None),
        ]
        rows = self.mapping(concepts, relationships).collect()
        self.assertEqual({(r.source_concept_id, r.target_concept_id) for r in rows},
                         {(1, 101), (101, 101)})

    def test_relationship_validity_independently_blocks_mapping(self):
        concepts = [self.concept(i) for i in range(1, 7)]
        concepts.append(self.concept(101, standard="S", start=AS_OF, end=AS_OF))
        relationships = [
            (1, 101, "Maps to", AS_OF, AS_OF, None),
            (2, 101, "Maps to", START, END, "D"),
            (3, 101, "Maps to", START, date(2026, 9, 30), None),
            (4, 101, "Maps to", date(2026, 10, 2), END, None),
            (5, 101, "Is a", START, END, None),
            (6, 101, "Maps to", None, END, None),
        ]
        self.assertEqual({
            (r.source_concept_id, r.target_concept_id)
            for r in self.mapping(concepts, relationships).collect()
        }, {(1, 101), (101, 101)})

    def test_active_dates_are_inclusive_and_missing_dates_do_not_pass(self):
        frame = self.frame([
            (1, AS_OF, AS_OF, None), (2, START, END, "D"),
            (3, None, END, None), (4, START, None, None),
            (5, date(2026, 10, 2), END, None),
            (6, START, date(2026, 9, 30), None),
        ], "id int,valid_start_date date,valid_end_date date,invalid_reason string")
        self.assertEqual([r.id for r in active(frame, AS_OF).collect()], [1])

    def test_canonical_system_does_not_guess_unsupported_system(self):
        frame = self.frame([
            (" SNOMED-CT ",), ("http://loinc.org",), ("CVX",),
            ("RxNorm",), ("unsupported-synthetic-system",), (None,),
        ], "system string")
        self.assertEqual(
            [r.system for r in frame.select(canonical_system(F.col("system")).alias("system")).collect()],
            ["SNOMED", "LOINC", "CVX", "RxNorm", None, None],
        )

    def test_vocabulary_code_reuse_is_informational_and_preserves_distinct_concepts(self):
        workshop = Workshop.__new__(Workshop)
        workshop.metrics = []
        workshop.as_of = AS_OF
        concepts = self.frame([
            self.concept(1, system="RxNorm Extension", code="synthetic-reused-code"),
            self.concept(2, system="RxNorm Extension", code="synthetic-reused-code"),
            self.concept(3, system="RxNorm Extension", code="synthetic-reused-code",
                         end=date(2026, 9, 30)),
            self.concept(4, system="SNOMED", code="synthetic-reused-code"),
        ], CONCEPT_SCHEMA).withColumn(
            "concept_name", F.lit("Fictional concept")
        ).withColumn("concept_class_id", F.lit("Fictional class"))
        workshop.concept_checks(concepts)
        self.assertIn(("concept_id_unique", 0, "PASS"), workshop.metrics)
        self.assertIn(("concept_required", 0, "PASS"), workshop.metrics)
        self.assertIn(("concept_code_reuse", 1, "INFO"), workshop.metrics)
        self.assertEqual({row.concept_id for row in concepts.collect()}, {1, 2, 3, 4})

    def test_vocabulary_duplicate_ids_and_missing_required_fields_still_block(self):
        for violation in ("duplicate_id", "missing_name"):
            with self.subTest(violation=violation):
                workshop = Workshop.__new__(Workshop)
                workshop.metrics = []
                workshop.as_of = AS_OF
                rows = [self.concept(1), self.concept(1, code="synthetic-other-code")]
                if violation == "missing_name":
                    rows = rows[:1]
                concepts = self.frame(rows, CONCEPT_SCHEMA).withColumn(
                    "concept_name", F.lit(None if violation == "missing_name" else "Fictional concept")
                ).withColumn("concept_class_id", F.lit("Fictional class"))
                expected = "concept_id_unique" if violation == "duplicate_id" else "concept_required"
                with self.assertRaisesRegex(ValueError, expected):
                    workshop.concept_checks(concepts)
                self.assertIn((expected, 1, "FAIL"), workshop.metrics)

    def test_key_reproducible_across_order_and_namespace_separator_safe(self):
        inputs = [("a|b", "c"), ("a", "b|c"), ("ab", "c"), ("a", "bc"),
                  ("comma,value", 'quoted"value'), ("café", "患者"),
                  ("back\\slash", "other"), ("123", "456")]
        def evaluate(rows, namespace):
            frame = self.frame(rows, "left string,right string")
            return {(r.left, r.right): r.id for r in frame.select(
                "*", key(namespace, F.col("left"), F.col("right")).alias("id")
            ).collect()}
        first = evaluate(inputs, "synthetic.person")
        self.assertEqual(first, evaluate(list(reversed(inputs)), "synthetic.person"))
        self.assertEqual(len(set(first.values())), len(inputs))
        self.assertTrue(set(first.values()).isdisjoint(
            evaluate(inputs, "fixture.person").values()))
        for values, identifier in first.items():
            self.assertEqual(identifier, stable_id("synthetic.person", *values))
            self.assertGreater(identifier, 0)

    def test_key_null_inputs_remain_null_and_numeric_keys_match_pure_helper(self):
        frame = self.frame([(None, 7), ("synthetic", 7)], "source string,number long")
        rows = frame.select("source", key(
            "synthetic", F.col("source"), F.col("number")
        ).alias("id")).collect()
        self.assertIsNone(rows[0].id)
        self.assertEqual(rows[1].id, stable_id("synthetic", "synthetic", 7))

    def test_standardize_orders_casts_and_adds_typed_optional_nulls(self):
        frame = self.frame([("7", "2026-10-01", "ignored")],
                           "identifier string,when string,extra string")
        result = standardize(frame, "identifier long!,missing double,when date!")
        self.assertEqual(result.columns, ["identifier", "missing", "when"])
        self.assertEqual(result.schema.simpleString(),
                         "struct<identifier:bigint,missing:double,when:date>")
        self.assertEqual(tuple(result.first()), (7, None, AS_OF))

    def test_missing_required_columns_block_write_before_any_storage_access(self):
        workshop = Workshop.__new__(Workshop)
        workshop.metrics = []
        frame = self.frame([("synthetic",)], "optional string")
        with self.assertRaisesRegex(ValueError, "required"):
            workshop.write("cdm", "person", frame, "person_id long!,optional string")
        self.assertEqual(workshop.metrics[-1][2], "FAIL")

    def test_explicit_null_required_column_also_blocks_write(self):
        workshop = Workshop.__new__(Workshop)
        workshop.metrics = []
        frame = self.frame([(None,)], "person_id long")
        with self.assertRaisesRegex(ValueError, "required"):
            workshop.write("cdm", "person", frame, "person_id long!")

    def test_clinical_events_route_by_mapped_domain_and_deduplicate_source(self):
        workshop = Workshop.__new__(Workshop)
        workshop.spark = self.spark
        workshop.as_of = AS_OF
        workshop.metrics = []
        workshop.run_id = "synthetic-run"
        source_schema = (
            "patient string,encounter string,code string,system string,"
            "start string,date string,value string,units string"
        )
        definitions = [
            ("conditions", "SNOMED", "synthetic-condition", 101, "Measurement"),
            ("medications", "RxNorm", "synthetic-drug", 201, "Drug"),
            ("immunizations", "CVX", "synthetic-vaccine", 202, "Drug"),
            ("procedures", "SNOMED", "synthetic-procedure", 301, "Condition"),
            ("observations", "LOINC", "synthetic-result", 401, "Procedure"),
        ]
        workshop.source_frames = {}
        mappings = []
        for name, system, code, target, domain in definitions:
            row = ("fictional-person", "fictional-visit", code, system,
                   "2026-09-01", "2026-09-01", "12.5", "synthetic-unit")
            workshop.source_frames[name] = self.frame(
                [row, row] if name == "conditions" else [row], source_schema
            )
            mappings.append((system, code, target + 1000, target, domain))
        mappings.append(("SNOMED", "synthetic-condition", 1101, 102, "Observation"))
        workshop.mapping = self.frame(mappings, (
            "vocabulary_id string,concept_code string,source_concept_id long,"
            "target_concept_id long,target_domain string"
        ))
        workshop.vocab = {"CONCEPT": self.frame([
            self.concept(901, system="UCUM", code="synthetic-unit",
                         domain="Unit", standard="S"),
        ], CONCEPT_SCHEMA)}
        written, routed = {}, {}

        def capture_write(schema, table, frame, specification=None):
            written[(schema, table)] = frame
            return frame

        with patch.object(self.spark, "createDataFrame", side_effect=self.frame), patch.object(
            workshop, "write", side_effect=capture_write
        ), patch.object(
            workshop, "read", side_effect=lambda schema, table: written[(schema, table)]
        ), patch.object(workshop, "cdm", side_effect=lambda table, frame: routed.update(
            {table: frame}
        )):
            workshop.clinical_events()

        expected = {
            "condition_occurrence": ("condition_concept_id", {301}),
            "drug_exposure": ("drug_concept_id", {201, 202}),
            "procedure_occurrence": ("procedure_concept_id", {401}),
            "measurement": ("measurement_concept_id", {101}),
            "observation": ("observation_concept_id", {102}),
        }
        for table, (column, concepts) in expected.items():
            with self.subTest(table=table):
                rows = routed[table].collect()
                self.assertEqual({row[column] for row in rows}, concepts)
                self.assertEqual(len(rows), len(concepts))
        measurements = routed["measurement"].first()
        self.assertEqual(measurements.value_as_number, 12.5)
        self.assertEqual(measurements.unit_concept_id, 901)
        self.assertEqual(routed["observation"].first().value_as_string, "12.5")
        evidence = written[("workshop", "event_evidence")].collect()
        self.assertEqual(len(evidence), 6)
        self.assertEqual(len({row.source_event_id for row in evidence}), 5)
        target_rows = written[("workshop", "event_target_crosswalk")].collect()
        self.assertEqual(len(target_rows), 6)
        for table, frame in routed.items():
            primary = f"{table}_id"
            self.assertEqual(
                {row.target_event_id for row in target_rows if row.target_table == table},
                {row[primary] for row in frame.select(primary).collect()},
            )
        self.assertTrue(all(row[2] != "FAIL" for row in workshop.metrics))
        self.assertEqual(written[("workshop", "event_quarantine")].count(), 0)
        self.assertTrue(all(
            row.quarantined_source_events == 0
            for row in written[("ops", "event_quality")].collect()
        ))

    def test_invalid_source_intervals_are_quarantined_without_changing_original_dates(self):
        workshop = Workshop.__new__(Workshop)
        workshop.spark = self.spark
        workshop.as_of = AS_OF
        workshop.metrics = []
        workshop.run_id = "synthetic-run"
        source_schema = (
            "patient string,encounter string,code string,system string,"
            "start string,stop string,date string"
        )
        workshop.source_frames = {
            name: self.frame([], source_schema)
            for name in ("conditions", "medications", "immunizations", "procedures", "observations")
        }
        invalid = (
            "fictional-person", "fictional-visit", "synthetic-invalid", "RxNorm",
            "2026-09-05 12:00:00", "2026-09-03 12:00:00", None,
        )
        workshop.source_frames["medications"] = self.frame([
            ("fictional-person", "fictional-visit", "synthetic-open", "RxNorm",
             "2026-09-01 12:00:00", None, None),
            ("fictional-person", "fictional-visit", "synthetic-bounded", "RxNorm",
             "2026-09-02 12:00:00", "2026-09-04 12:00:00", None),
            invalid,
            invalid,
            ("fictional-person", "fictional-visit", "synthetic-reversed-time", "RxNorm",
             "2026-09-05 12:00:00", "2026-09-05 11:00:00", None),
        ], source_schema)
        workshop.source_frames["procedures"] = self.frame([
            ("fictional-person", "fictional-visit", "synthetic-invalid-procedure", "SNOMED",
             "2026-09-06 12:00:00", "2026-09-01 12:00:00", None),
        ], source_schema)
        workshop.mapping = self.frame([], (
            "vocabulary_id string,concept_code string,source_concept_id long,"
            "target_concept_id long,target_domain string"
        ))
        workshop.vocab = {"CONCEPT": self.frame([], CONCEPT_SCHEMA)}
        written, routed = {}, {}

        def capture_write(schema, table, frame, specification=None):
            written[(schema, table)] = frame
            return frame

        with patch.object(self.spark, "createDataFrame", side_effect=self.frame), patch.object(
            workshop, "write", side_effect=capture_write
        ), patch.object(
            workshop, "read", side_effect=lambda schema, table: written[(schema, table)]
        ), patch.object(workshop, "cdm", side_effect=lambda table, frame: routed.update(
            {table: frame}
        )):
            workshop.clinical_events()
        quarantine = written[("workshop", "event_quarantine")]
        self.assertEqual(quarantine.count(), 3)
        self.assertEqual(quarantine.select("source_event_id").distinct().count(), 3)
        self.assertEqual(
            {(row.run_id, row.reason_code) for row in quarantine.collect()},
            {("synthetic-run", "end_before_start")},
        )
        dates = quarantine.filter("source_code = 'synthetic-invalid'").select(
            F.date_format("event_datetime", "yyyy-MM-dd HH:mm:ss").alias("original_start"),
            F.date_format("end_datetime", "yyyy-MM-dd HH:mm:ss").alias("original_end"),
        ).first()
        self.assertEqual(tuple(dates), ("2026-09-05 12:00:00", "2026-09-03 12:00:00"))
        quality = {row.source_table: row for row in written[("ops", "event_quality")].collect()}
        medications = quality["medications"]
        self.assertEqual(
            (medications.source_rows, medications.deduplicated_source_events,
             medications.accepted_source_events, medications.quarantined_source_events),
            (5, 4, 2, 2),
        )
        self.assertEqual(
            (quality["procedures"].accepted_source_events,
             quality["procedures"].quarantined_source_events),
            (0, 1),
        )
        reconciliation = written[("ops", "medications_reconciliation")].first()
        self.assertEqual(
            (reconciliation.raw_rows, reconciliation.deduplicated_rows,
             reconciliation.accepted_source_events, reconciliation.quarantined_source_events),
            (5, 4, 2, 2),
        )
        self.assertEqual(workshop.source_frames["medications"].count(), 5)
        self.assertEqual(written[("workshop", "event_evidence")].count(), 2)
        self.assertEqual(written[("workshop", "event_target_crosswalk")].count(), 2)
        self.assertEqual(routed["procedure_occurrence"].count(), 0)
        self.assertEqual(
            {(row.drug_source_value, row.drug_exposure_start_date, row.drug_exposure_end_date)
             for row in routed["drug_exposure"].collect()},
            {
                ("synthetic-open", date(2026, 9, 1), date(2026, 9, 1)),
                ("synthetic-bounded", date(2026, 9, 2), date(2026, 9, 4)),
            },
        )
        self.assertIn(("medications.quarantined_date_ranges", 2, "INFO"), workshop.metrics)

    def test_published_reversed_drug_dates_still_fail_validation(self):
        with self.memory_workshop() as (workshop, written):
            workshop.vocab = {"CONCEPT": self.frame([], CONCEPT_SCHEMA)}
            written[("cdm", "person")] = self.frame(
                [(1, 2000, 1, 1)], "person_id long,year_of_birth int,month_of_birth int,day_of_birth int"
            )
            written[("cdm", "drug_exposure")] = self.frame([
                (11, 1, "2026-09-05", "2026-09-03"),
            ], "drug_exposure_id long,person_id long,"
               "drug_exposure_start_date date,drug_exposure_end_date date")
            workshop.events = self.frame([], "person_id long,event_date date")
            with self.assertRaisesRegex(ValueError, "drug_exposure.date_order"):
                workshop.core_checks()

    def test_context_crosswalks_demographics_visits_and_core_rejection(self):
        with self.memory_workshop() as (workshop, written):
            workshop.config = SimpleNamespace(
                synthea_state="Fictional State", synthea_state_abbreviation="ZZ"
            )
            workshop.source_frames = {
                "patients": self.frame([
                    ("fictional-a", "1970-02-03", None, "M", "white", "nonhispanic",
                     "Fictional State", "Fictional City", "00000"),
                    ("fictional-b", "1965-09-04", "2026-09-15", "F", "black", "hispanic",
                     "Fictional State", "Fictional City", "00000"),
                ], "id string,birthdate date,deathdate date,gender string,race string,"
                   "ethnicity string,state string,city string,zip string"),
                "organizations": self.frame([
                    ("fictional-org", "Fictional Clinic", 11.0, "fictional-market-a"),
                    ("fictional-org", "Fictional Clinic", 22.0, "fictional-market-b"),
                ], "id string,name string,revenue double,market string"),
                "providers": self.frame(
                    [("fictional-provider", "Fictional Provider", "fictional-org")],
                    "id string,name string,organization string",
                ),
                "encounters": self.frame([
                    ("fictional-ip", "fictional-a", "inpatient", "2026-09-01", "2026-09-03",
                     "fictional-provider", "fictional-org"),
                    ("fictional-op", "fictional-a", "ambulatory", "2026-09-04", None,
                     "fictional-provider", "fictional-org"),
                    ("fictional-er", "fictional-b", "emergency", "2026-09-05", "2026-09-05",
                     "fictional-provider", "fictional-org"),
                ], "id string,patient string,encounterclass string,start timestamp,"
                   "stop timestamp,provider string,organization string"),
            }
            concepts = []
            for identifier, system, code, domain, name in [
                (901, "Gender", "M", "Gender", "Male"),
                (902, "Gender", "F", "Gender", "Female"),
                (903, "Race", "synthetic-white-code", "Race", "White"),
                (904, "Race", "synthetic-black-code", "Race", "Black or African American"),
                (905, "Ethnicity", "synthetic-nonhispanic-code", "Ethnicity", "Not Hispanic or Latino"),
                (906, "Ethnicity", "synthetic-hispanic-code", "Ethnicity", "Hispanic or Latino"),
                (907, "Visit", "IP", "Visit", "Inpatient Visit"),
                (908, "Visit", "OP", "Visit", "Outpatient Visit"),
                (909, "Visit", "ER", "Visit", "Emergency Room Visit"),
                (1001, "SNOMED", "synthetic-condition", "Condition", "Fictional Condition"),
            ]:
                concepts.append(self.concept(
                    identifier, system=system, code=code, domain=domain, standard="S"
                ) + (name,))
            workshop.vocab = {"CONCEPT": self.frame(
                concepts, CONCEPT_SCHEMA + ",concept_name string"
            )}
            workshop.events = self.frame([], "person_id long,event_date date")
            workshop.context()
            care_sites = written[("cdm", "care_site")].collect()
            self.assertEqual(len(care_sites), 1)
            self.assertEqual(
                (care_sites[0].care_site_id, care_sites[0].care_site_source_value,
                 care_sites[0].care_site_name),
                (stable_id("synthea.care_site", "fictional-org"), "fictional-org", "Fictional Clinic"),
            )
            people = {row.person_source_value: row for row in workshop.person.collect()}
            person = people["fictional-a"]
            self.assertEqual(
                (person.year_of_birth, person.month_of_birth, person.day_of_birth),
                (1970, 2, 3),
            )
            self.assertIsNone(person.birth_datetime)
            self.assertEqual(
                (person.gender_concept_id, person.race_concept_id, person.ethnicity_concept_id),
                (901, 903, 905),
            )
            self.assertEqual(
                (people["fictional-b"].race_concept_id, people["fictional-b"].ethnicity_concept_id),
                (904, 906),
            )
            self.assertEqual(person.person_id, stable_id("synthea.person", "fictional-a"))
            visits = {row.visit_source_value: row for row in workshop.visits.collect()}
            self.assertEqual({name: row.visit_concept_id for name, row in visits.items()},
                             {"inpatient": 907, "ambulatory": 908, "emergency": 909})
            self.assertEqual(visits["ambulatory"].visit_start_date,
                             visits["ambulatory"].visit_end_date)
            self.assertEqual(
                {row.synthea_encounter_id: row.visit_occurrence_id
                 for row in written[("workshop", "visit_crosswalk")].collect()},
                {name: stable_id("synthea.visit", name)
                 for name in ("fictional-ip", "fictional-op", "fictional-er")},
            )
            self.assertEqual(
                {row.synthea_patient_id: row.person_id
                 for row in written[("workshop", "person_crosswalk")].collect()},
                {name: stable_id("synthea.person", name)
                 for name in ("fictional-a", "fictional-b")},
            )
            self.assertEqual({row.state for row in written[("cdm", "location")].collect()}, {"ZZ"})
            self.assertTrue(all(
                not row.screening_coverage_proven
                for row in written[("workshop", "coverage_assertion")].collect()
            ))
            workshop.core_checks()
            valid_visits = written[("cdm", "visit_occurrence")]
            written[("cdm", "visit_occurrence")] = valid_visits.withColumn("person_id", F.lit(999))
            with self.assertRaisesRegex(ValueError, "visit_occurrence.person"):
                workshop.core_checks()
            written[("cdm", "visit_occurrence")] = valid_visits
            workshop.events = self.frame(
                [(person.person_id, date(1969, 1, 1))], "person_id long,event_date date"
            )
            with self.assertRaisesRegex(ValueError, "event_before_birth"):
                workshop.core_checks()
            workshop.source_frames["organizations"] = workshop.source_frames["organizations"].unionByName(
                self.frame([
                    ("fictional-org", "Conflicting Fictional Clinic", 33.0, "fictional-market-c"),
                ], "id string,name string,revenue double,market string")
            )
            with self.assertRaisesRegex(ValueError, "care_site.unique"):
                workshop.context()

    def test_scenarios_zero_data_overlap_selection_and_separate_actual_fixture(self):
        with self.memory_workshop() as (workshop, written):
            first = stable_id("synthea.person", "fictional-a")
            second = stable_id("synthea.person", "fictional-b")
            workshop.person = self.frame([(first,), (second,)], "person_id long")
            workshop.visits = self.frame([
                (first, 21, "inpatient", "2026-09-01"),
                (first, 22, "ambulatory", "2026-09-02"),
                (second, 23, "emergency", "2026-09-03"),
            ], "person_id long,visit_occurrence_id long,visit_source_value string,visit_start_date date")
            workshop.events = self.frame([
                (first, 11, "conditions", "2026-09-01", 1001, "Condition", 21, None, None),
                (first, 12, "conditions", "2026-09-01", 1002, "Condition", 21, None, None),
                (first, 12, "conditions", "2026-09-01", 1002, "Condition", 21, None, None),
                (second, 13, "conditions", "2026-09-03", 1003, "Condition", 23, None, None),
                (second, 14, "conditions", "2026-10-02", 1001, "Condition", 23, None, None),
                (first, 15, "observations", "2026-09-01", 2001, "Measurement", 21,
                 "6.7", "synthetic-percent"),
            ], "person_id long,source_event_id long,source_table string,event_date date,"
               "concept_id long,domain_id string,visit_occurrence_id long,"
               "source_value string,unit_source_value string")
            workshop.mapping = self.frame([
                ("SNOMED", "44054006", 1001, 1001, "Condition"),
                ("SNOMED", "13645005", 1002, 1002, "Condition"),
                ("SNOMED", "52448006", 1003, 1003, "Condition"),
                ("LOINC", "4548-4", 2001, 2001, "Measurement"),
                ("LOINC", "29771-3", 2002, 2002, "Measurement"),
            ], "vocabulary_id string,concept_code string,source_concept_id long,"
               "target_concept_id long,target_domain string")
            workshop.vocab = {
                "CONCEPT": self.frame([
                    self.concept(identifier, standard="S", domain=domain)
                    for identifier, domain in [
                        (1001, "Condition"), (1002, "Condition"), (1003, "Condition"),
                        (1004, "Condition"), (2001, "Measurement"), (2002, "Measurement"),
                    ]
                ], CONCEPT_SCHEMA),
                "CONCEPT_ANCESTOR": self.frame(
                    [(1001, 1004)], "ancestor_concept_id long,descendant_concept_id long"
                ),
            }
            written[("workshop", "person_crosswalk")] = self.frame(
                [(first, "fictional-a"), (second, "fictional-b")],
                "person_id long,synthea_patient_id string",
            )
            workshop.gold_root = "fictional-gold-root"
            gold = self.frame(
                [("fictional-a", 71), ("fictional-b", 72)],
                "patient_id string,patient_key long",
            )
            with patch.object(self.spark, "createDataFrame", side_effect=self.frame), patch(
                "pyspark.sql.readwriter.DataFrameReader.load", return_value=gold
            ) as gold_read:
                sets = workshop.scenarios()
                workshop.fixture(sets)
            gold_read.assert_called_once_with(
                "fictional-gold-root/Tables/conformed/dim_patient"
            )
            register = {
                (row.track, row.candidate): row
                for row in written[("workshop", "candidate_readiness")].collect()
            }
            self.assertEqual(set(register), {(track, name) for track, name, _ in CANDIDATES})
            self.assertEqual(len(register), 26)
            self.assertEqual(register[(1, "hypertension")].person_count, 0)
            self.assertEqual(register[(1, "hypertension")].readiness, "unavailable")
            self.assertEqual(register[(0, "dementia")].person_count, 1)
            self.assertEqual(register[(1, "t2d")].concept_count, 2)
            self.assertEqual(register[(1, "t2d")].readiness, "supported")
            for row in register.values():
                self.assertTrue(row.permissible_demo)
                self.assertTrue(row.missing_evidence)
                self.assertTrue(row.dependency)
                self.assertTrue(row.reference_check_version)
            self.assertEqual({
                row.vocabulary_version
                for row in written[("workshop", "concept_set")].collect()
            }, {"synthetic-vocabulary-test"})
            for track in (2, 6):
                self.assertEqual(register[(track, "copd")].person_count, 1)
                self.assertEqual(register[(track, "copd")].event_count, 1)
            totals = written[("workshop", "overall_cohort_totals")].first()
            self.assertEqual((totals.unique_people, totals.unique_source_events), (2, 3))
            self.assertEqual(written[("workshop", "scenario_selection")].first().candidate, "t2d")
            self.assertEqual(
                [row.person_id for row in written[("workshop", "selected_cohort")].collect()],
                [first],
            )
            lab = written[("workshop", "selected_cohort_lab_coverage")].first()
            self.assertEqual((lab.people_with_recorded_hba1c, lab.recorded_hba1c_events,
                              lab.numeric_result_rows), (1, 1, 1))
            inventory = written[("workshop", "candidate_evidence_inventory")].filter(
                (F.col("candidate") == "t2d") & (F.col("source_table") == "observations")
            ).collect()
            self.assertEqual(len(inventory), 1)
            self.assertEqual(
                (inventory[0].unit_source_value, inventory[0].people_with_recorded_evidence,
                 inventory[0].recorded_source_events),
                ("synthetic-percent", 1, 1),
            )
            self.assertEqual(
                inventory[0].evidence_scope,
                "person_linked_availability_only_not_disease_specific_or_complete_history",
            )
            crosswalk = written[("workshop", "gold_patient_crosswalk")].collect()
            self.assertEqual({row.person_id for row in crosswalk}, {first, second})
            self.assertTrue(all(row.crosswalk_status == "verified_source_identifier"
                                for row in crosswalk))
            fixture_people = written[("fixture", "person")].collect()
            fixture_ids = {row.person_id for row in fixture_people}
            self.assertEqual(len(fixture_ids), 10)
            self.assertTrue(fixture_ids.isdisjoint({first, second}))
            self.assertTrue(all(
                row.person_id == stable_id("fixture.person", row.person_source_value)
                for row in fixture_people
            ))
            self.assertEqual(
                {row.classification: row["count"]
                 for row in written[("fixture", "screening_summary")].collect()},
                {"up_to_date": 3, "potential_gap": 2, "unknown": 3, "not_eligible": 2},
            )
            proportion = written[("fixture", "screening_gap_proportion")].first()
            self.assertEqual((proportion.numerator, proportion.denominator, proportion.proportion),
                             (2, 5, 0.4))
            self.assertEqual(written[("fixture", "measurement")].count(), 5)
            for inactive in ("observation", "procedure_occurrence"):
                self.assertEqual(written[("fixture", inactive)].count(), 0)
                self.assertEqual(
                    written[("fixture", inactive)].schema.simpleString(),
                    self.frame([], SCHEMAS[inactive]).schema.simpleString(),
                )
            self.assertEqual(written[("fixture", "screening_events")].count(), 6)
            self.assertEqual(workshop.person.count(), 2)


class AthenaAccessTests(unittest.TestCase):
    def setUp(self):
        self.workshop = Workshop.__new__(Workshop)
        self.workshop.config = SimpleNamespace(
            omop_athena_url="https://syntheticstorage.blob.core.windows.net/athena/"
        )
        self.workshop.utils = Mock()
        self.workshop.utils.credentials.getToken.return_value = "synthetic-token"
        self.workshop.spark = Mock()

    def test_forbidden_stops_before_build_writes_with_configured_account_reminder(self):
        response = Mock(status_code=403, text="synthetic-private-response")
        with patch("omop_spark.requests.head", return_value=response):
            with self.assertRaises(ValueError) as caught:
                self.workshop.build()
        message = str(caught.exception)
        self.assertIn("HTTP 403", message)
        self.assertIn("enable Public network access", message)
        self.assertIn("'syntheticstorage'", message)
        self.assertIn("Storage Blob Data Reader", message)
        self.assertIn("Keep anonymous blob access disabled", message)
        self.assertNotIn("synthetic-private-response", message)
        self.assertNotIn("synthetic-token", message)
        self.workshop.spark.assert_not_called()
        self.assertEqual(self.workshop.spark.mock_calls, [])
        self.assertEqual(self.workshop.utils.fs.mock_calls, [])
        response.close.assert_called_once_with()

    def test_success_uses_authenticated_metadata_only_request_without_redirects(self):
        response = Mock(status_code=200)
        with patch("omop_spark.requests.head", return_value=response) as head, patch(
            "omop_spark.requests.get"
        ) as download:
            self.workshop.athena_preflight()
        head.assert_called_once_with(
            "https://syntheticstorage.blob.core.windows.net/athena/CONCEPT.csv",
            headers={
                "Authorization": "Bearer synthetic-token",
                "x-ms-version": "2021-06-08",
            },
            allow_redirects=False, timeout=(30, 60),
        )
        download.assert_not_called()
        response.close.assert_called_once_with()
        self.assertEqual(response.method_calls, [unittest.mock.call.close()])

    def test_other_http_failures_do_not_misreport_forbidden_or_include_response_body(self):
        for status in (301, 401, 404, 500):
            with self.subTest(status=status):
                response = Mock(status_code=status, text="synthetic-private-response")
                with patch("omop_spark.requests.head", return_value=response):
                    with self.assertRaises(ValueError) as caught:
                        self.workshop.athena_preflight()
                message = str(caught.exception)
                self.assertIn(f"HTTP {status}", message)
                self.assertNotIn("Public network access", message)
                self.assertNotIn("synthetic-private-response", message)
                response.close.assert_called_once_with()

    def test_connection_errors_are_sanitized(self):
        from requests import ConnectionError

        with patch("omop_spark.requests.head", side_effect=ConnectionError(
            "synthetic-private-request-details"
        )):
            with self.assertRaises(ValueError) as caught:
                self.workshop.athena_preflight()
        rendered = "".join(traceback.format_exception(caught.exception))
        self.assertIn("Athena access preflight could not connect", rendered)
        self.assertNotIn("synthetic-private-request-details", rendered)
        self.assertTrue(caught.exception.__suppress_context__)

    def test_invalid_or_signed_urls_are_rejected_before_authenticated_request(self):
        for root in (
            "http://syntheticstorage.blob.core.windows.net/athena",
            "https://syntheticstorage.blob.core.windows.net/athena?sig=synthetic",
        ):
            with self.subTest(root=root):
                self.workshop.config.omop_athena_url = root
                with patch("omop_spark.requests.head") as head:
                    with self.assertRaisesRegex(ValueError, "unsigned Azure Blob container"):
                        self.workshop.athena_preflight()
                head.assert_not_called()
        self.workshop.utils.credentials.getToken.assert_not_called()


class BuildFailureTests(unittest.TestCase):
    def test_secondary_diagnostic_write_failures_keep_original_exception_sanitized(self):
        for failing_diagnostic in ("state", "validation"):
            with self.subTest(failing_diagnostic=failing_diagnostic):
                workshop = Workshop.__new__(Workshop)
                workshop.spark = Mock()
                workshop.utils = Mock()
                workshop.utils.fs.exists.return_value = False
                workshop.utils.fs.put.return_value = True
                workshop.files = "fictional-files"
                workshop.lock = "fictional-lock"
                workshop.locked = False
                workshop.run_id = "synthetic-run"
                workshop.metrics = [("synthetic-check", 1, "FAIL")]
                workshop.athena_preflight = Mock()
                workshop.baseline = Mock(side_effect=ValueError("synthetic-initial-row-text"))
                workshop.write = Mock(side_effect=ValueError("synthetic-secondary-row-text"))

                def state(value):
                    if value == "FAILED" and failing_diagnostic == "state":
                        raise ValueError("synthetic-secondary-row-text")

                workshop.state = Mock(side_effect=state)
                try:
                    workshop.build()
                except RuntimeError as error:
                    rendered = "".join(traceback.format_exception(error))
                    self.assertIn("run_id=synthetic-run", rendered)
                    self.assertIn("Failed checks: synthetic-check (invalid_count=1)", str(error))
                    self.assertNotIn("synthetic-initial-row-text", rendered)
                    self.assertNotIn("synthetic-secondary-row-text", rendered)
                    self.assertTrue(error.__suppress_context__)
                else:
                    self.fail("A failed build must raise a sanitized RuntimeError")
                self.assertEqual(
                    [call.args[0] for call in workshop.state.call_args_list],
                    ["IN_PROGRESS", "FAILED"],
                )
                workshop.athena_preflight.assert_called_once_with()
                workshop.utils.fs.rm.assert_called_once_with("fictional-lock", False)


if __name__ == "__main__":
    unittest.main()
