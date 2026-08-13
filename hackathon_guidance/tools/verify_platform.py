"""Static verification suite for the Multi-AMC shared Fabric platform.

Runs the checks that can be executed without a Fabric workspace or a Spark
session, so that generator drift, schema drift between the Gold notebook and
the semantic models, malformed Fabric item definitions, and non-portable
hardcoded values are caught before deployment.

Usage:
    python hackathon_guidance/tools/verify_platform.py
    python hackathon_guidance/tools/verify_platform.py --verbose

Exit code 0 means every check passed.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
GENERATOR = REPO_ROOT / "hackathon_guidance" / "tools" / "generate_shared_platform.py"
MODELING_ROOT = REPO_ROOT / "modeling"
DATA_ENGINEERING_ROOT = REPO_ROOT / "data_engineering"
GOLD_NOTEBOOK = (
    DATA_ENGINEERING_ROOT
    / "05 - Build Gold Dimensional Model.Notebook"
    / "notebook-content.py"
)
VARIABLE_LIBRARY = DATA_ENGINEERING_ROOT / "MultiAMC_Config.VariableLibrary"

SKIP_DIRECTORIES = {".git", "node_modules", "__pycache__", ".venv"}


class Results:
    def __init__(self, verbose: bool) -> None:
        self.verbose = verbose
        self.failures: list[str] = []
        self.checks = 0

    def check(self, name: str, ok: bool, detail: str = "") -> bool:
        self.checks += 1
        if ok:
            if self.verbose:
                print(f"  PASS {name} {detail}".rstrip())
        else:
            self.failures.append(f"{name}: {detail}")
            print(f"  FAIL {name}: {detail}")
        return ok


def iter_files(root: Path, suffix: str):
    for path in root.rglob(f"*{suffix}"):
        if any(part in SKIP_DIRECTORIES for part in path.parts):
            continue
        yield path


def load_generator_module():
    """Import the generator without executing main()."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("generate_shared_platform", GENERATOR)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def check_json_parses(results: Results) -> None:
    print("[1/9] JSON definitions parse")
    count = 0
    for path in iter_files(REPO_ROOT, ".json"):
        count += 1
        try:
            json.loads(path.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError as error:
            results.check("json-parse", False, f"{path.relative_to(REPO_ROOT)}: {error}")
    results.check("json-parse", True, f"({count} files)")


def check_python_parses(results: Results) -> None:
    print("[2/9] Python sources parse")
    count = 0
    for path in iter_files(REPO_ROOT, ".py"):
        count += 1
        try:
            ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError as error:
            results.check(
                "python-parse", False, f"{path.relative_to(REPO_ROOT)}: {error}"
            )
    results.check("python-parse", True, f"({count} files)")


# Fabric injects these into notebook globals; nothing else may be undefined.
FABRIC_INJECTED_GLOBALS = frozenset(
    {"spark", "sc", "notebookutils", "mssparkutils", "display", "displayHTML"}
)


def check_undefined_names(results: Results) -> None:
    """Catch NameError before a notebook burns an hour of compute to find it.

    ast.parse only proves a file is syntactically valid. A notebook that calls
    an unimported name parses cleanly, passes every other gate here, and then
    dies at runtime partway through publication. That is precisely the class of
    defect this platform cannot absorb during a live event, so it is a hard gate
    rather than an advisory lint.
    """
    print("[3/9] Notebooks and tools have no undefined names")
    try:
        from pyflakes.api import check as pyflakes_check
        from pyflakes.reporter import Reporter
    except ImportError:
        results.check(
            "undefined-names",
            False,
            "pyflakes is not installed; run pip install -r requirements.txt",
        )
        return

    class Collector(Reporter):
        def __init__(self) -> None:
            self.messages: list[str] = []

        def unexpectedError(self, filename, msg):
            self.messages.append(f"{filename}: {msg}")

        def syntaxError(self, filename, msg, lineno, offset, text):
            self.messages.append(f"{filename}:{lineno}: {msg}")

        def flake(self, message):
            from pyflakes import messages as pyflakes_messages

            if not isinstance(message, pyflakes_messages.UndefinedName):
                return
            if message.message_args and message.message_args[0] in FABRIC_INJECTED_GLOBALS:
                return
            self.messages.append(str(message))

    reporter = Collector()
    count = 0
    for path in iter_files(REPO_ROOT, ".py"):
        count += 1
        pyflakes_check(path.read_text(encoding="utf-8"), str(path), reporter)
    results.check(
        "undefined-names",
        not reporter.messages,
        "; ".join(reporter.messages[:5]) or f"({count} files)",
    )


def check_generator_determinism(results: Results) -> None:
    """Regenerating with default bindings must not change tracked artifacts."""
    print("[4/9] Generator is deterministic and matches checked-in artifacts")
    if shutil.which("git") is None:
        results.check("generator-determinism", True, "(skipped: git unavailable)")
        return
    backup = Path(tempfile.mkdtemp(prefix="amc-modeling-")) / "modeling"
    shutil.copytree(MODELING_ROOT, backup)
    try:
        completed = subprocess.run(
            [sys.executable, str(GENERATOR)],
            capture_output=True,
            text=True,
            cwd=str(REPO_ROOT),
        )
        if completed.returncode != 0:
            results.check(
                "generator-runs", False, completed.stderr.strip()[-400:] or "non-zero exit"
            )
            return
        status = subprocess.run(
            ["git", "status", "--porcelain", "--", "modeling"],
            capture_output=True,
            text=True,
            cwd=str(REPO_ROOT),
        )
        drift = status.stdout.strip()
        results.check(
            "generator-determinism",
            not drift,
            drift[:400] or "no drift",
        )
    finally:
        shutil.rmtree(MODELING_ROOT, ignore_errors=True)
        shutil.copytree(backup, MODELING_ROOT)
        shutil.rmtree(backup.parent, ignore_errors=True)


def _leaf_name(value: str) -> str:
    """Spark names a column by the segment after the last frame qualifier."""
    return value.rsplit(".", 1)[-1]


def _calls_named(source: str, name: str) -> list[ast.Call]:
    """Every call whose callee ends in `name`, ignoring the module qualifier.

    Structural checks have to inspect the call that was actually written. A
    substring search reports a pass against code where the fix was reverted,
    which is worse than having no check at all.
    """
    tree = ast.parse(source)
    found: list[ast.Call] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Attribute) and func.attr == name:
            found.append(node)
        elif isinstance(func, ast.Name) and func.id == name:
            found.append(node)
    return found


def _assignment_source(source: str, target: str) -> str | None:
    """Source text of the last assignment binding `target`."""
    tree = ast.parse(source)
    latest: str | None = None
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign):
            continue
        for bound in node.targets:
            if isinstance(bound, ast.Name) and bound.id == target:
                latest = ast.get_source_segment(source, node.value)
    return latest


def _function_source(source: str, name: str) -> str | None:
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return ast.get_source_segment(source, node)
    return None


def _reduces_to_one_row_per_key(source: str, frame: str, key: str) -> bool:
    """True when `frame` is grouped by `key`, so its output is one row per key."""
    for call in _calls_named(source, "groupBy"):
        func = call.func
        if not isinstance(func, ast.Attribute):
            continue
        receiver = ast.get_source_segment(source, func.value) or ""
        if _leaf_name(receiver.strip()) != frame:
            continue
        if any(_constant_str_arg(call, index) == key for index in range(len(call.args))):
            return True
    return False


def _constant_str_arg(node: ast.Call, index: int = 0) -> str | None:
    if len(node.args) > index and isinstance(node.args[index], ast.Constant):
        value = node.args[index].value
        if isinstance(value, str):
            return value
    return None


def _alias_of(node: ast.AST) -> str | None:
    """Return the column name produced by a select() argument, if knowable."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return _leaf_name(node.value)
    if isinstance(node, ast.Call):
        func = node.func
        if isinstance(func, ast.Attribute):
            # An explicit alias always wins over the underlying expression.
            if func.attr in {"alias", "name"}:
                value = _constant_str_arg(node)
                return _leaf_name(value) if value is not None else None
            # An unaliased F.col("frame.column") publishes "column".
            if func.attr in {"col", "column"}:
                value = _constant_str_arg(node)
                return _leaf_name(value) if value is not None else None
        return None
    return None


def _first_select(node: ast.AST) -> ast.Call | None:
    """Breadth-first search for the outermost .select(...) call."""
    frontier: list[ast.AST] = [node]
    while frontier:
        current = frontier.pop(0)
        if (
            isinstance(current, ast.Call)
            and isinstance(current.func, ast.Attribute)
            and current.func.attr == "select"
        ):
            return current
        frontier.extend(ast.iter_child_nodes(current))
    return None


def extract_notebook_schemas(source: str) -> dict[str, list[str]]:
    """Map assigned dim_/fact_ frame names to their final select column list."""
    tree = ast.parse(source)
    schemas: dict[str, list[str]] = {}
    for statement in tree.body:
        if not isinstance(statement, ast.Assign) or len(statement.targets) != 1:
            continue
        target = statement.targets[0]
        if not isinstance(target, ast.Name):
            continue
        if not target.id.startswith(("dim_", "fact_")):
            continue
        select_call = _first_select(statement.value)
        if select_call is None or select_call.keywords:
            continue
        columns = [_alias_of(argument) for argument in select_call.args]
        if not columns or any(column is None for column in columns):
            continue
        schemas[target.id] = [column for column in columns if column]
    return schemas


def check_gold_schema_contract(results: Results, generator) -> None:
    """The Gold notebook must publish exactly the columns the models declare."""
    print("[5/9] Gold notebook columns match semantic model declarations")
    notebook_schemas = extract_notebook_schemas(
        GOLD_NOTEBOOK.read_text(encoding="utf-8")
    )
    declared = generator.TABLES
    compared = 0
    for table_name, (_schema, columns) in declared.items():
        expected = [name for name, _type in columns]
        actual = notebook_schemas.get(table_name)
        if actual is None:
            # Silently skipping an unreadable frame would hide real drift.
            results.check(
                f"schema-contract:{table_name}",
                False,
                "could not extract the notebook select list for this table",
            )
            continue
        compared += 1
        missing = [column for column in expected if column not in actual]
        extra = [column for column in actual if column not in expected]
        detail = ""
        if missing:
            detail += f"missing in notebook: {missing} "
        if extra:
            detail += f"not declared in model: {extra}"
        results.check(f"schema-contract:{table_name}", not (missing or extra), detail)
        if not missing and not extra and expected != actual:
            results.check(
                f"schema-order:{table_name}",
                True,
                "column order differs (not fatal)",
            )
    results.check(
        "schema-contract-coverage",
        compared == len(declared),
        f"compared {compared} of {len(declared)} declared tables against the notebook",
    )


def check_value_sets(results: Results) -> None:
    """Every declared variable must be overridden explicitly in every value set."""
    print("[6/9] Variable Library value sets are complete and well typed")
    variables = json.loads((VARIABLE_LIBRARY / "variables.json").read_text("utf-8"))[
        "variables"
    ]
    declared_types = {item["name"]: item["type"] for item in variables}
    expected_python = {"String": str, "Integer": int, "Boolean": bool}
    for path in (VARIABLE_LIBRARY / "valueSets").glob("*.json"):
        payload = json.loads(path.read_text("utf-8"))
        overrides = {item["name"]: item["value"] for item in payload["variableOverrides"]}
        missing = sorted(set(declared_types) - set(overrides))
        unknown = sorted(set(overrides) - set(declared_types))
        results.check(
            f"valueset-complete:{path.stem}",
            not missing and not unknown,
            f"missing={missing} unknown={unknown}",
        )
        for name, value in overrides.items():
            if name not in declared_types:
                continue
            expected = expected_python[declared_types[name]]
            ok = isinstance(value, expected) and not (
                expected is int and isinstance(value, bool)
            )
            results.check(
                f"valueset-type:{path.stem}:{name}",
                ok,
                f"expected {declared_types[name]}, got {type(value).__name__}",
            )

    # A notebook reading CONFIG.does_not_exist parses cleanly, passes the
    # undefined-name gate because CONFIG is defined, and then fails at runtime.
    # This is the same failure class as a missing import: only the Fabric
    # runtime would otherwise catch it, and only mid-run.
    referenced: dict[str, set[str]] = {}
    for path in sorted(DATA_ENGINEERING_ROOT.glob("*.Notebook/notebook-content.py")):
        source = path.read_text(encoding="utf-8")
        names = re.findall(r"\bCONFIG\.([A-Za-z_][A-Za-z0-9_]*)", source)
        # Optional values are read through getattr with a fallback, which the
        # attribute pattern above cannot see. They still have to be declared.
        names += re.findall(
            r"\bgetattr\(\s*CONFIG\s*,\s*[\"']([A-Za-z_][A-Za-z0-9_]*)[\"']", source
        )
        for name in names:
            referenced.setdefault(name, set()).add(path.parent.name)
    undeclared = sorted(
        f"{name} ({', '.join(sorted(referenced[name]))})"
        for name in referenced
        if name not in declared_types
    )
    results.check(
        "config-attributes-declared",
        not undeclared,
        "; ".join(undeclared) or f"({len(referenced)} attributes)",
    )


def check_tmdl_sanity(results: Results) -> None:
    """Each TMDL table declares exactly one key column."""
    print("[7/9] TMDL tables declare exactly one key column")
    tables = list(MODELING_ROOT.glob("*.SemanticModel/definition/tables/*.tmdl"))
    results.check("tmdl-tables-present", bool(tables), f"{len(tables)} table files")
    for path in tables:
        text = path.read_text(encoding="utf-8")
        key_count = len(re.findall(r"^\t\tisKey$", text, flags=re.MULTILINE))
        results.check(
            f"tmdl-single-key:{path.parent.parent.parent.name}/{path.stem}",
            key_count == 1,
            f"isKey count = {key_count}",
        )


def check_portability(results: Results, generator) -> None:
    """No tenant-specific identifier or foreign absolute path outside the defaults."""
    print("[8/9] No stray tenant identifiers or foreign absolute paths")
    default_values = set(generator.DEFAULT_TARGET.values())
    guid_pattern = re.compile(
        r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
        r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b"
    )
    windows_path = re.compile(r"[A-Za-z]:\\\\?Users\\\\?[A-Za-z0-9._-]+")

    offenders: list[str] = []
    for suffix in (".py", ".js", ".json", ".tmdl", ".md"):
        for path in iter_files(REPO_ROOT, suffix):
            relative = path.relative_to(REPO_ROOT).as_posix()
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            for match in windows_path.finditer(text):
                offenders.append(f"{relative}: absolute user path {match.group(0)!r}")

    results.check(
        "no-foreign-absolute-paths",
        not offenders,
        "; ".join(offenders[:5]) or "none",
    )

    # Any GUID outside the generator's defaults is a portability hazard, not just
    # the FauxUni ones. /modeling is excluded because it is regenerated from
    # DEFAULT_TARGET, and .platform logical IDs are Fabric item identities that
    # travel with the repository by design.
    allowed_guids = {
        value
        for value in generator.DEFAULT_TARGET.values()
        if guid_pattern.fullmatch(str(value))
    } | {str(generator.NAMESPACE)}
    stray: list[str] = []
    for suffix in (".py", ".js", ".md", ".json", ".yml", ".yaml"):
        for path in iter_files(REPO_ROOT, suffix):
            if path == GENERATOR or MODELING_ROOT in path.parents:
                continue
            relative = path.relative_to(REPO_ROOT).as_posix()
            if path.name == ".platform" or relative.endswith(".platform"):
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            for match in guid_pattern.finditer(text):
                if match.group(0) not in allowed_guids:
                    stray.append(f"{relative}: {match.group(0)}")
    results.check(
        "no-stray-tenant-guids",
        not stray,
        "; ".join(stray[:5]) or "none",
    )
    results.check(
        "generator-defaults-present",
        len(default_values) == 4,
        f"{len(default_values)} default bindings",
    )


def check_notebook_config_contract(results: Results) -> None:
    """Notebook logic must derive geography and code systems from configuration."""
    print("[9/9] Notebooks derive geography and code systems from configuration")
    gold = GOLD_NOTEBOOK.read_text(encoding="utf-8")
    silver = (
        DATA_ENGINEERING_ROOT
        / "04 - Build Source-Separated Silver.Notebook"
        / "notebook-content.py"
    ).read_text(encoding="utf-8")
    synthea = (
        DATA_ENGINEERING_ROOT
        / "01 - Generate Synthea Data.Notebook"
        / "notebook-content.py"
    ).read_text(encoding="utf-8")

    # The diagnosis dimension and every fact must hash one canonical coding
    # system, or every diagnosis foreign key orphans at Gold build time.
    results.check(
        "diagnosis-code-system-canonical",
        'F.lit("SNOMED")' not in gold and "CODE_SYSTEM_SNOMED" in gold,
        "facts must hash CODE_SYSTEM_SNOMED, not a bare literal",
    )
    results.check(
        "diagnosis-dimension-normalized",
        "canonical_code_system(" in gold
        and gold.count("canonical_code_system(") >= 2,
        "dim_diagnosis must normalize the source system value",
    )

    # Preventive screening lookups must survive Synthea description wording.
    silver_code = "\n".join(
        line for line in silver.splitlines() if not line.strip().startswith("#")
    )
    results.check(
        "preventive-mammography-pattern",
        "mammogra" in silver_code and "mammogram" not in silver_code,
        "match the mammograph* stem, not the exact word 'mammogram'",
    )

    # Geography must follow synthea_state rather than the original NC constants.
    # Scanning only notebook 01 let the same defect survive in notebook 05's
    # state benchmark, so every notebook is checked.
    hardcoded_state = []
    for notebook_path in sorted(DATA_ENGINEERING_ROOT.glob("*.Notebook/notebook-content.py")):
        for number, line in enumerate(
            notebook_path.read_text(encoding="utf-8").splitlines(), start=1
        ):
            stripped = line.strip()
            if stripped.startswith("#"):
                continue
            if "North Carolina" in stripped or '"NC"' in stripped:
                hardcoded_state.append(f"{notebook_path.parent.name}:{number}: {stripped}")
    results.check(
        "synthea-state-not-hardcoded",
        not hardcoded_state,
        "; ".join(hardcoded_state[:3]) or "none",
    )

    # Synthea seeds only the patient stream from -s. Without -cs the clinician
    # UUIDs behind dim_provider.provider_key change on every run.
    results.check(
        "synthea-clinician-seed-pinned",
        '"-cs"' in synthea,
        "run_synthea must pass -cs so provider keys are stable",
    )

    silver_transform = (
        DATA_ENGINEERING_ROOT
        / "02 - Transform Synthea Bronze to Silver.Notebook"
        / "notebook-content.py"
    ).read_text(encoding="utf-8")

    # Synthea exports payers and organizations once per market run with differing
    # per-run statistics, so both must be reduced to one row per id or the Gold
    # dimension keys are not unique and Direct Lake cannot build relationships.
    #
    # These assert the operations themselves rather than the presence of a name.
    # A substring check passes on reverted code, which is worse than no check:
    # it reports assurance the platform has not actually earned.
    results.check(
        "dim-payer-deduplicated",
        _reduces_to_one_row_per_key(gold, "payers", "id"),
        "dim_payer must group synthea.payers by id",
    )

    organizations_src = _assignment_source(silver_transform, "organizations")
    results.check(
        "organizations-deduplicated",
        organizations_src is not None
        and "organization_totals" in organizations_src
        and "row_number" in organizations_src,
        "organizations must join deduplicated attributes to summed totals",
    )
    # Scoped to the supplements assignment. A file-wide substring would be
    # satisfied by the same text in a comment or an unrelated frame, and would
    # report the organizations message for a supplements defect.
    supplements_src = _assignment_source(silver_transform, "supplements")
    results.check(
        "supplements-deduplicated",
        supplements_src is not None
        and 'dropDuplicates(["organization_id"])' in supplements_src,
        "facility_supplemental must be one row per organization_id",
    )

    # dim_date must cover dates the facts emit beyond the encounter window, so
    # assert the sequence bounds are padded rather than the raw encounter range.
    date_bounds_padded = False
    for call in _calls_named(gold, "sequence"):
        if len(call.args) != 2:
            continue
        lower = ast.dump(call.args[0])
        upper = ast.dump(call.args[1])
        date_bounds_padded = (
            "date_sub" in lower
            and "date_add" in upper
            and "greatest" in upper
            and "current_date" in upper
        )
        if date_bounds_padded:
            break
    results.check(
        "dim-date-covers-fact-dates",
        date_bounds_padded,
        "dim_date sequence must pad below min(start) and above max(stop)/today",
    )

    # The run-state machine has to be able to contradict a stale PASS.
    state_args = {
        _constant_str_arg(call, 0)
        for call in _calls_named(gold, "write_publication_state")
    }
    writer = _function_source(gold, "write_publication_state") or ""
    results.check(
        "publication-state-separate",
        {"IN_PROGRESS", "FAILED", "COMPLETE"} <= state_args
        and 'mode("append")' in writer
        and "PUBLICATION_STATE_TARGET" in writer
        and "VALIDATION_TARGET" not in writer,
        "publication_state must append IN_PROGRESS/FAILED/COMPLETE to its own table",
    )

    variables = json.loads((VARIABLE_LIBRARY / "variables.json").read_text("utf-8"))[
        "variables"
    ]
    sources = [("variables.json", {item["name"]: item["value"] for item in variables})]
    for path in sorted((VARIABLE_LIBRARY / "valueSets").glob("*.json")):
        payload = json.loads(path.read_text("utf-8"))
        sources.append(
            (path.stem, {item["name"]: item["value"] for item in payload["variableOverrides"]})
        )

    for label, values in sources:
        abbreviation = str(values.get("synthea_state_abbreviation", "")).strip()
        results.check(
            f"synthea-state-abbreviation:{label}",
            len(abbreviation) == 2 and abbreviation.isalpha(),
            f"got {abbreviation!r}",
        )
        try:
            markets = json.loads(values["synthea_markets"])
            systems = json.loads(values["synthea_health_systems"])
        except (KeyError, ValueError) as error:
            results.check(f"synthea-config-parses:{label}", False, str(error))
            continue
        results.check(f"synthea-config-parses:{label}", True, "")
        market_ok = bool(markets) and all(
            {"city", "seed", "market_name"} <= set(market)
            and str(market["market_name"]).strip()
            for market in markets
        )
        results.check(
            f"synthea-markets-shape:{label}",
            market_ok,
            "each market needs city, seed and a non-empty market_name",
        )
        results.check(
            f"synthea-health-systems-shape:{label}",
            bool(systems)
            and all(isinstance(name, str) and name.strip() for name in systems),
            f"{len(systems) if isinstance(systems, list) else 'not a list'} systems",
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    results = Results(args.verbose)
    generator = load_generator_module()

    check_json_parses(results)
    check_python_parses(results)
    check_undefined_names(results)
    check_generator_determinism(results)
    check_gold_schema_contract(results, generator)
    check_value_sets(results)
    check_tmdl_sanity(results)
    check_portability(results, generator)
    check_notebook_config_contract(results)

    print()
    if results.failures:
        print(f"FAILED {len(results.failures)} of {results.checks} checks")
        return 1
    print(f"OK {results.checks} checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
