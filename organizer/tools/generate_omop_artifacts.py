"""Generate offline Fabric OMOP artifacts; never call the Fabric service."""

from __future__ import annotations

import ast
import json
import symtable
import uuid
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "fabric_workspace"
LIBRARY = DATA / "AMC-OMOP.VariableLibrary"
NAMESPACE = uuid.uuid5(uuid.NAMESPACE_URL, "urn:fy27-amc-hackathon:omop-workshop")
BUILD_NAME = "06 - Build OMOP Workshop"
EXPLORE_NAME = "07 - Explore OMOP Workshop"
VARIABLES = (
    ("omop_enabled", "Boolean", False,
     "Opt-in isolated OMOP workshop. Existing environment defaults remain disabled."),
    ("omop_lakehouse_name", "String", "OMOPLakehouse",
     "Separate schema-enabled OMOP destination in the current workspace."),
    ("omop_cdm_version", "String", "5.4",
     "OMOP CDM schema version; independent of the vocabulary release."),
    ("omop_vocabulary_version", "String", "v5.0 29-AUG-26",
     "Pinned Athena vocabulary release; actual package hashes are verified at build time."),
    ("omop_athena_url", "String", "https://fuusncstorage.blob.core.windows.net/athena",
     "Unsigned private container URL. Runtime identity must already have read access."),
    ("omop_assessment_date", "String", "",
     "ISO date; empty auto-pins maximum encounter date from the first Silver snapshot."),
)


def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def write_json(path: Path, value: dict) -> None:
    write(path, json_text(value))


def json_text(value: dict) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


def platform_definition(kind: str, name: str, description: str) -> dict:
    return {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/"
                   "gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": kind, "displayName": name, "description": description},
        "config": {"version": "2.0", "logicalId": str(uuid.uuid5(NAMESPACE, f"{kind}:{name}"))},
    }


def platform(path: Path, kind: str, name: str, description: str) -> None:
    write_json(path / ".platform", platform_definition(kind, name, description))


def markdown(text: str) -> str:
    return "\n# MARKDOWN ********************\n\n" + "\n".join(
        f"# {line}" if line else "#" for line in text.strip().splitlines()
    ) + "\n"


def code(text: str, parameters: bool = False) -> str:
    metadata = ""
    if parameters:
        metadata = '\n# METADATA ********************\n\n# META {"tags": ["parameters"]}\n'
    return "\n# CELL ********************\n\n" + text.strip() + "\n" + metadata


def notebook_header(lakehouse: str) -> str:
    metadata = {
        "kernel_info": {"name": "synapse_pyspark"},
        "dependencies": {"lakehouse": {
            "default_lakehouse_name": lakehouse,
            "default_lakehouse_id": "",
            "default_lakehouse_workspace_id": "",
        }},
    }
    return "# Fabric notebook source\n\n# METADATA ********************\n\n" + "\n".join(
        "# META " + line for line in json.dumps(metadata, indent=2).splitlines()
    ) + "\n"


def embedded_modules() -> tuple[str, list[tuple[str, str]]]:
    """Preserve source text, hoisting future imports and removing local imports by AST."""
    futures: list[str] = []
    sections: list[tuple[str, str]] = []
    for module in ("omop_workshop", "omop_spark"):
        path = Path(__file__).with_name(f"{module}.py")
        source = path.read_text(encoding="utf-8")
        lines = source.splitlines(keepends=True)
        nodes = ast.parse(source, filename=str(path)).body
        omitted: set[int] = set()
        for node in nodes:
            if isinstance(node, ast.ImportFrom) and node.module == "__future__":
                statement = "".join(lines[node.lineno - 1:node.end_lineno]).strip()
                if statement not in futures:
                    futures.append(statement)
                omitted.update(range(node.lineno - 1, node.end_lineno))
            elif isinstance(node, ast.ImportFrom) and node.module == "omop_workshop":
                if any(alias.name == "*" for alias in node.names):
                    raise ValueError("Wildcard module imports cannot be safely embedded")
                if any(alias.asname for alias in node.names):
                    raise ValueError("Aliased module imports require explicit embedding support")
                omitted.update(range(node.lineno - 1, node.end_lineno))
        # Chunk only at top-level definitions: a class remains intact so notebook
        # cells never depend on hidden exec/rebinding or broken Python indentation.
        boundaries = [0] + [
            node.lineno - 1 for node in nodes
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
        ] + [len(lines)]
        for index, (start, end) in enumerate(zip(boundaries, boundaries[1:])):
            chunk = "".join(line for number, line in enumerate(lines[start:end], start)
                            if number not in omitted).strip()
            if not chunk:
                continue
            label = f"{module}: imports and definitions" if index == 0 else (
                f"{module}: " + next(
                    node.name for node in nodes
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                    and node.lineno - 1 == start
                )
            )
            sections.append((label, chunk))
    return "\n".join(futures), sections


def library_cells() -> str:
    futures, sections = embedded_modules()
    result = code(futures)
    result += markdown("""
## Embedded implementation

Portable contracts are followed by Spark execution. These are the organizer
Python modules prepared for review and embedded verbatim, except the local-module import is
removed by AST and future imports are hoisted. No resource-folder packaging,
wheel installation, `%pip`, or driver path manipulation is required.
Alternative: publish a versioned wheel/Environment after that deployment path
has its own validation. Regenerate these notebooks after source changes.
""")
    for label, source in sections:
        why = (
            "The runtime class stays in one code cell to preserve ordinary Python class "
            "scope. Its methods are grouped in source order: configuration and read paths; "
            "snapshot and vocabulary; context and clinical events; checks and scenarios; "
            "fixture; ready/build/reset. Use notebook code search for `def ready`, "
            "`def build`, or `def reset`. No method executes merely by defining this class."
            if label.endswith(": Workshop") else
            "Visible source definition; evaluated locally in this notebook, not fetched from a package."
        )
        result += markdown(f"### {label}\n\n{why}")
        result += code(source)
    return result


CONFIGURATION = """
CONFIG = notebookutils.variableLibrary.getLibrary("AMC-OMOP")
enabled = str(CONFIG.omop_enabled).strip().lower()
if enabled not in {"true", "false"}:
    raise ValueError("omop_enabled must be Boolean true or false")
if enabled != "true":
    raise ValueError("OMOP is disabled; baseline notebooks remain independent")
if str(CONFIG.omop_cdm_version) != "5.4":
    raise ValueError("Only CDM 5.4 is implemented")
if not str(CONFIG.omop_lakehouse_name).strip():
    raise ValueError("An isolated OMOP lakehouse name is required")
assessment_date = str(CONFIG.omop_assessment_date).strip()
athena_url = str(CONFIG.omop_athena_url).strip()
vocabulary_version = str(CONFIG.omop_vocabulary_version).strip()
if not athena_url or not vocabulary_version:
    raise ValueError("Pinned Athena location and vocabulary version are required")
"""


def check_notebook(source: str, name: str) -> None:
    tree = ast.parse(source, filename=name)
    compile(tree, name, "exec")
    # Resolve references across cells, allowing only Fabric-provided globals.
    table = symtable.symtable(source, name, "exec")
    defined = {symbol.get_name() for symbol in table.get_symbols()
               if symbol.is_assigned() or symbol.is_imported() or symbol.is_namespace()}
    import builtins
    allowed = defined | set(dir(builtins)) | {
        "spark", "notebookutils", "display", "__name__", "__file__",
    }
    missing: set[str] = set()

    def visit(scope: symtable.SymbolTable) -> None:
        for symbol in scope.get_symbols():
            if symbol.is_referenced() and symbol.is_global() and symbol.get_name() not in allowed:
                missing.add(symbol.get_name())
        for child in scope.get_children():
            visit(child)

    visit(table)
    if missing:
        raise ValueError(f"{name}: undefined globals: {', '.join(sorted(missing))}")


def render_notebook(name: str, description: str, source: str) -> dict[Path, str]:
    check_notebook(source, name)
    folder = DATA / f"{name}.Notebook"
    return {
        folder / ".platform": json_text(platform_definition("Notebook", name, description)),
        folder / "notebook-content.py": source,
    }


def render_notebooks() -> dict[Path, str]:
    """Render and validate notebook contents without writing files."""
    library = library_cells()
    futures, _ = embedded_modules()
    build = notebook_header("OMOPLakehouse") + markdown("""
# 06 - Build OMOP Workshop

Synthetic, educational, disposable; not clinically validated.

## Contents
- [Run parameters](#run-parameters)
- [Configuration and safety](#configuration-and-safety)
- [Embedded implementation](#embedded-implementation)
- [Explicit dispatch](#explicit-dispatch)

This opt-in path follows ready source-separated Silver and baseline Gold.
It never invokes baseline generation or modifies baseline models/ontology.
Separate `cdm`, `vocab`, `workshop`, `fixture`, and `ops` namespaces isolate
standard tables, extensions, fictional evidence, and publication metadata.
An `omop` schema in Silver is an alternative, deliberately not used here.
""")
    build += code(futures)
    build += markdown("## Run parameters\n\nDefault is build. Reset is never implicit or a retry action.")
    build += code('stage = "build"\nreset_confirmation = ""', parameters=True)
    build += markdown("""
## Configuration and safety

The active Variable Library value set is authoritative. The deployment binder
must attach the configured destination in this same workspace. Empty assessment
date pins from the Silver snapshot, not from wall-clock time.
Private Athena access uses the existing runtime identity; no signed URLs,
credentials, public-access changes, or network changes are configured here.
Before any build writes, an authenticated HEAD request checks access to the first
Athena file without downloading rows. HTTP 403 stops with a reminder to enable
Public network access on the configured storage account and allow the Fabric
runtime. This is a point-in-time check, not a guarantee for subsequent downloads.
Network changes remain a manual organizer action; keep anonymous blob access
disabled. An approved private endpoint is an alternative to public networking.

Vocabulary concepts are identified by `concept_id`, not by source code alone.
Reused active vocabulary codes are retained and counted as `INFO`; duplicate
concept IDs, missing required fields, and broken references still block builds.
Shared Synthea organizations can appear in several market exports. Identical
mapped care-site payloads are consolidated before publication; differing
attributes for the same care-site ID remain a blocking uniqueness error.

Source events with an end timestamp before their start are quarantined in
`workshop.event_quarantine`, retaining original dates and source linkage without
altering Silver. They are excluded from clinical tables and cohort evidence.
`ops.event_quality` reports accepted and quarantined counts for every source,
even when all its events are rejected. Published date checks remain blocking.
Alternative: correct and explicitly refresh the source rather than quarantine.
""") + code(CONFIGURATION)
    build += library.removeprefix(code(futures))
    build += markdown("""
## Explicit dispatch

Build validates independent publication state; `ready` verifies matching output
versions before returning a run ID. Reset requires exactly
`RESET OMOPLakehouse` (or the configured destination name), deletes only the
runtime's explicit OMOP allowlist, and does not build automatically afterwards.
Investigate an interrupted build/lock before reset. Do not bypass a failed gate.
""")
    build += code("""
if stage not in {"build", "ready", "reset"}:
    raise ValueError("stage must be build, ready, or reset")
if stage == "reset" and reset_confirmation != f"RESET {CONFIG.omop_lakehouse_name}":
    raise ValueError("Exact configured-destination reset confirmation is required")
workshop = Workshop(spark, notebookutils, CONFIG)
if stage == "build":
    run_id = workshop.build()
    print(f"OMOP publication complete; run_id={run_id}")
elif stage == "ready":
    run_id = workshop.ready()
    print(f"OMOP publication gate passed; run_id={run_id}")
else:
    workshop.reset(reset_confirmation)
    print("Allowlisted OMOP reset complete; no baseline artifacts changed")
""")
    rendered = render_notebook(
        BUILD_NAME, "Opt-in isolated OMOP workshop build, completion gate, and explicit reset.", build,
    )

    explore = notebook_header("OMOPLakehouse") + markdown("""
# 07 - Explore OMOP Workshop

Synthetic and educational; no clinical, screening-action, or CMS-performance
claims. This notebook is read-only: it does not build, reset, regenerate source,
or display person/event rows.

## Contents
- [Configuration and safety](#configuration-and-safety)
- [Embedded implementation](#embedded-implementation)
- [Completion gate](#completion-gate)
- [Data quality exclusions](#data-quality-exclusions)
- [Candidate readiness aggregates](#candidate-readiness-aggregates)
- [Selected cohort reuse](#selected-cohort-reuse)
- [Isolated FIT summary](#isolated-fit-summary)

The shared cohort and its utilization reuse membership from one completed run.
Fictional FIT data is separately namespaced and has no invented Gold crosswalk.
""")
    explore += markdown("## Configuration and safety\n\nResolve the same active configuration as the builder.")
    # Future imports must precede executable configuration in a combined Python file.
    explore += code(futures) + code(CONFIGURATION)
    # Avoid duplicating the already hoisted future-import code cell.
    explore += library.removeprefix(code(futures))
    explore += markdown("""
## Completion gate

Every read below follows the independent publication gate. A previous validation
table is not proof that the latest run completed. SQL endpoint sync can lag
Spark/Delta; do not rerun a successful build merely for endpoint lag.
""") + code("""
workshop = Workshop(spark, notebookutils, CONFIG)
run_id = workshop.ready()
print(f"Reading completed OMOP run; run_id={run_id}")
""")
    explore += markdown("""
## Data quality exclusions

Source events with reversed date ranges are excluded from clinical and cohort
outputs, not repaired by swapping or clamping dates. These counts describe the
resulting evidence limitations. Original dates and source linkage remain in
the private `workshop.event_quarantine` table for authorized review; no
quarantined person/event rows are displayed here.
""") + code("""
display(workshop.read("ops", "event_quality").orderBy("source_table"))
""")
    explore += markdown("""
## Candidate readiness aggregates

All six tracks and dementia remain visible, including limited/unavailable
candidates. Counts represent recorded evidence, not validated disease severity,
screening eligibility, or statistical adequacy. Never sum overlapping cohort
counts; the overall total uses unique people/events.
""") + code("""
display(workshop.read("workshop", "candidate_readiness").select(
    "track", "candidate", "population", "person_count", "event_count",
    "readiness", "reason", "assessment_date",
).orderBy("track", "candidate"))
display(workshop.read("workshop", "overall_cohort_totals"))
""")
    explore += markdown("""
## Selected cohort reuse

Selection is a proposal pending organizer review. This second analysis reuses
the selected recorded-condition cohort; recorded visits do not establish
complete follow-up, readmissions, treatment effectiveness, or clinical outcomes.
HbA1c coverage is displayed only as unit-stratified aggregates, not trends or
unsupported unit conversions. Missing events are not negative findings.
""") + code("""
display(workshop.read("workshop", "scenario_selection"))
display(workshop.read("workshop", "selected_cohort_utilization").orderBy(
    "calendar_year", "visit_source_value",
))
display(workshop.read("workshop", "selected_cohort_lab_coverage"))
""")
    explore += markdown("""
## Isolated FIT summary

Fixed fictional assessment: October 1, 2026. Expected: 3 up to date,
2 potential gaps, 3 unknown, 2 not eligible. The potential-gap proportion is
2 / 5 = 40% among assessable eligible people, never 2 / 10. Unknown eligibility,
coverage, status, or intent never becomes a care recommendation.
""") + code("""
display(workshop.read("fixture", "screening_summary").orderBy("classification"))
display(workshop.read("fixture", "screening_gap_proportion"))
""")
    rendered.update(render_notebook(
        EXPLORE_NAME, "Read-only completed-run OMOP aggregate workshop exploration.", explore,
    ))
    return rendered


def generate_notebooks() -> None:
    for path, content in render_notebooks().items():
        write(path, content)


def generate_configuration() -> None:
    variables_path = LIBRARY / "variables.json"
    definition = json.loads(variables_path.read_text(encoding="utf-8"))
    by_name = {variable["name"]: variable for variable in definition["variables"]}
    for name, kind, default, note in VARIABLES:
        if name not in by_name:
            variable = {"name": name, "note": note, "type": kind, "value": default}
            definition["variables"].append(variable)
            by_name[name] = variable
    write_json(variables_path, definition)
    defaults = {name: variable["value"] for name, variable in by_name.items()}
    target = dict(defaults)
    target.update(environment_name="AMC-HDAA-DE", omop_enabled=True,
                  synthea_force_reload=False, synthea_reference_date="20261001")
    target_path = LIBRARY / "valueSets" / "AMC-HDAA-DE.json"
    paths = sorted(set((LIBRARY / "valueSets").glob("*.json")) | {target_path})
    for path in paths:
        values = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/"
                       "variableLibrary/definition/valueSet/1.0.0/schema.json",
            "name": path.stem,
            "variableOverrides": [
                {"name": name, "value": value}
                for name, value in target.items() if value != defaults[name]
            ],
        }
        values["variableOverrides"] = [
            entry for entry in values["variableOverrides"]
            if entry["name"] not in defaults
            or type(entry["value"]) is not type(defaults[entry["name"]])
            or entry["value"] != defaults[entry["name"]]
        ]
        write_json(path, values)
    settings_path = LIBRARY / "settings.json"
    settings = json.loads(settings_path.read_text(encoding="utf-8"))
    if "AMC-HDAA-DE" not in settings["valueSetsOrder"]:
        settings["valueSetsOrder"].append("AMC-HDAA-DE")
    write_json(settings_path, settings)


def main() -> None:
    lakehouse = DATA / "OMOPLakehouse.Lakehouse"
    platform(lakehouse, "Lakehouse", "OMOPLakehouse",
             "Isolated schema-enabled synthetic educational OMOP workshop destination.")
    write_json(lakehouse / "lakehouse.metadata.json", {"defaultSchema": "dbo"})
    generate_notebooks()
    generate_configuration()
    print("Generated offline OMOP artifacts; syntax and undefined-global checks passed. No deployment.")


if __name__ == "__main__":
    main()
