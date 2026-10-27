"""Static verification suite for the Multi-AMC shared Fabric platform.

Runs the checks that can be executed without a Fabric workspace or a Spark
session, so that generator drift, schema drift between the Gold notebook and
the semantic models, malformed Fabric item definitions, and non-portable
hardcoded values are caught before deployment.

Usage:
    python organizer/tools/verify_platform.py
    python organizer/tools/verify_platform.py --verbose

Exit code 0 means every check passed.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
GENERATOR = REPO_ROOT / "organizer" / "tools" / "generate_shared_platform.py"
WORKSPACE_ROOT = REPO_ROOT / "fabric_workspace"
GOLD_NOTEBOOK = (
    WORKSPACE_ROOT
    / "05 - Build Gold Dimensional Model.Notebook"
    / "notebook-content.py"
)
VARIABLE_LIBRARY = WORKSPACE_ROOT / "AMC-OMOP.VariableLibrary"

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
    print("[1/10] JSON definitions parse")
    count = 0
    for path in iter_files(REPO_ROOT, ".json"):
        count += 1
        try:
            json.loads(path.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError as error:
            results.check("json-parse", False, f"{path.relative_to(REPO_ROOT)}: {error}")
    results.check("json-parse", True, f"({count} files)")


def check_python_parses(results: Results) -> None:
    print("[2/10] Python sources parse")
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
    print("[3/10] Notebooks and tools have no undefined names")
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
    """Compare generated modeling items without rewriting the workspace tree."""
    print("[4/10] Generator is deterministic and matches checked-in artifacts")
    generator = load_generator_module()
    with tempfile.TemporaryDirectory(prefix="amc-modeling-check-") as directory:
        generator.MODELING_ROOT = Path(directory)
        try:
            generator.apply_target(generator.resolve_target([]))
            generator.generate_artifacts()
        except Exception as error:
            results.check(
                "generator-runs", False, str(error)[-400:] or type(error).__name__
            )
            return
        expected = modeling_files(generator.MODELING_ROOT)
        actual = modeling_files(WORKSPACE_ROOT)
        drift = sorted(
            name for name in expected.keys() | actual.keys()
            if expected.get(name) != actual.get(name)
        )
        results.check(
            "generator-determinism",
            bool(expected) and not drift,
            ", ".join(drift)[:400] if drift else ("no drift" if expected else "no generated items"),
        )


def modeling_items(root: Path) -> list[Path]:
    return [*root.glob("*.SemanticModel"), *root.glob("*.Ontology")]


def modeling_files(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for item in modeling_items(root)
        for path in item.rglob("*")
        if path.is_file()
    }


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
    print("[5/10] Gold notebook columns match semantic model declarations")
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
    """Validate inherited defaults and sparse, well-typed value set overrides."""
    print("[6/10] Variable Library value sets inherit defaults and are well typed")
    variables = json.loads((VARIABLE_LIBRARY / "variables.json").read_text("utf-8"))[
        "variables"
    ]
    declared_types = {item["name"]: item["type"] for item in variables}
    defaults = {item["name"]: item["value"] for item in variables}
    expected_python = {"String": str, "Integer": int, "Boolean": bool}
    for path in (VARIABLE_LIBRARY / "valueSets").glob("*.json"):
        payload = json.loads(path.read_text("utf-8"))
        overrides = {item["name"]: item["value"] for item in payload["variableOverrides"]}
        unknown = sorted(set(overrides) - set(declared_types))
        redundant = sorted(
            name for name, value in overrides.items()
            if name in defaults and type(value) is type(defaults[name]) and value == defaults[name]
        )
        results.check(
            f"valueset-overrides:{path.stem}",
            not unknown and not redundant and len(overrides) == len(payload["variableOverrides"]),
            f"unknown={unknown} redundant={redundant}",
        )
        for name, value in {**defaults, **overrides}.items():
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
    for path in sorted(WORKSPACE_ROOT.glob("*.Notebook/notebook-content.py")):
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
    print("[7/10] TMDL tables declare exactly one key column")
    tables = list(WORKSPACE_ROOT.glob("*.SemanticModel/definition/tables/*.tmdl"))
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
    print("[8/10] No stray tenant identifiers or foreign absolute paths")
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
    # the FauxUni ones. Only generated modeling item folders are excluded, not
    # their shared workspace root. Notebook/config portability remains checked.
    # .platform logical IDs travel with the repository by design.
    allowed_guids = {
        value
        for value in generator.DEFAULT_TARGET.values()
        if guid_pattern.fullmatch(str(value))
    } | {str(generator.NAMESPACE)}
    # Data pipelines reference notebooks by logical ID, which Fabric Git sync
    # remaps to the target workspace, and use an all-zero workspace placeholder.
    allowed_guids.add("00000000-0000-0000-0000-000000000000")
    for platform_file in REPO_ROOT.glob("*/*/.platform"):
        allowed_guids.update(
            m.group(0).lower()
            for m in guid_pattern.finditer(platform_file.read_text(encoding="utf-8"))
        )
    stray: list[str] = []
    generated_items = modeling_items(WORKSPACE_ROOT)
    for suffix in (".py", ".js", ".md", ".json", ".yml", ".yaml"):
        for path in iter_files(REPO_ROOT, suffix):
            if path == GENERATOR or any(item in path.parents for item in generated_items):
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
    print("[9/10] Notebooks derive geography and code systems from configuration")
    gold = GOLD_NOTEBOOK.read_text(encoding="utf-8")
    silver = (
        WORKSPACE_ROOT
        / "04 - Build Source-Separated Silver.Notebook"
        / "notebook-content.py"
    ).read_text(encoding="utf-8")
    synthea = (
        WORKSPACE_ROOT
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
    for notebook_path in sorted(WORKSPACE_ROOT.glob("*.Notebook/notebook-content.py")):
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
        WORKSPACE_ROOT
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
            (path.stem, {**sources[0][1],
                         **{item["name"]: item["value"] for item in payload["variableOverrides"]}})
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


def _call_leaf_name(node: ast.Call) -> str | None:
    if isinstance(node.func, ast.Name):
        return node.func.id
    if isinstance(node.func, ast.Attribute):
        return node.func.attr
    return None


def _names_in(node: ast.AST) -> set[str]:
    return {item.id for item in ast.walk(node) if isinstance(item, ast.Name)}


def _calls_function(node: ast.AST, names: set[str]) -> bool:
    return any(
        isinstance(item, ast.Call) and _call_leaf_name(item) in names
        for item in ast.walk(node)
    )


def _directionality_classifier(source: str) -> tuple[set[str], int]:
    """Return the classifier's possible values and explicit branch count."""
    tree = ast.parse(source)
    for call in ast.walk(tree):
        if (
            not isinstance(call, ast.Call)
            or _call_leaf_name(call) != "withColumn"
            or _constant_str_arg(call) != "directionality"
            or len(call.args) < 2
        ):
            continue
        expression = call.args[1]
        states: set[str] = set()
        branch_count = 0
        for branch in ast.walk(expression):
            if not isinstance(branch, ast.Call):
                continue
            name = _call_leaf_name(branch)
            value_index = 1 if name == "when" else 0
            if name not in {"when", "otherwise"} or len(branch.args) <= value_index:
                continue
            value = branch.args[value_index]
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                states.add(value.value)
                if name == "when":
                    branch_count += 1
        return states, branch_count
    return set(), 0


def _mentions_directionality(node: ast.AST) -> bool:
    return any(
        (isinstance(item, ast.Name) and item.id == "directionality")
        or (isinstance(item, ast.Attribute) and item.attr == "directionality")
        or (
            isinstance(item, ast.Constant)
            and item.value == "directionality"
        )
        for item in ast.walk(node)
    )


def _compared_directionality_states(node: ast.AST, states: set[str]) -> set[str]:
    compared: set[str] = set()
    for comparison in ast.walk(node):
        if not isinstance(comparison, ast.Compare):
            continue
        operands = [comparison.left, *comparison.comparators]
        for left, operator, right in zip(
            operands, comparison.ops, operands[1:]
        ):
            if not isinstance(operator, ast.Eq):
                continue
            pairs = ((left, right), (right, left))
            for possible_state, value in pairs:
                if (
                    isinstance(possible_state, ast.Constant)
                    and possible_state.value in states
                    and _mentions_directionality(value)
                ):
                    compared.add(possible_state.value)
    return compared


def _is_null_expression(node: ast.AST) -> bool:
    if isinstance(node, ast.Constant):
        return node.value is None
    if not isinstance(node, ast.Call):
        return False
    if _call_leaf_name(node) == "lit" and node.args:
        return _is_null_expression(node.args[0])
    if (
        _call_leaf_name(node) == "cast"
        and isinstance(node.func, ast.Attribute)
    ):
        return _is_null_expression(node.func.value)
    return False


def _directionality_consumer_issues(
    source: str, states: set[str], label: str
) -> tuple[list[str], int]:
    """Find when/otherwise consumers that collapse multiple domain states."""
    tree = ast.parse(source)
    issues: list[str] = []
    consumers = 0
    for call in ast.walk(tree):
        if (
            not isinstance(call, ast.Call)
            or _call_leaf_name(call) != "otherwise"
            or not isinstance(call.func, ast.Attribute)
            or not call.args
        ):
            continue
        compared = _compared_directionality_states(call.func.value, states)
        if not compared:
            continue
        consumers += 1
        missing = states - compared
        # One state may deliberately use the terminal NULL fallback. Two or
        # more missing states means a bare binary consumer has collapsed a
        # multi-valued domain; a non-NULL fallback silently assigns a direction.
        exhaustive = not missing or (
            len(missing) == 1 and _is_null_expression(call.args[0])
        )
        if not exhaustive:
            issues.append(
                f"{label}:{call.lineno}: compared={sorted(compared)} "
                f"missing={sorted(missing)}"
            )
    return issues, consumers


def _function_node(source: str, name: str) -> ast.FunctionDef | None:
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return node
    return None


def _assigned_node(scope: ast.AST, name: str) -> ast.AST | None:
    assigned: ast.AST | None = None
    for node in ast.walk(scope):
        if not isinstance(node, ast.Assign):
            continue
        if any(
            isinstance(target, ast.Name) and target.id == name
            for target in node.targets
        ):
            assigned = node.value
    return assigned


def _is_integral_or_none(node: ast.AST) -> bool:
    if isinstance(node, ast.Constant):
        return node.value is None or (
            isinstance(node.value, int) and not isinstance(node.value, bool)
        )
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "int"
    ):
        return True
    if isinstance(node, ast.IfExp):
        return _is_integral_or_none(node.body) and _is_integral_or_none(node.orelse)
    return False


def _validation_writer_coerces_metric_values(source: str) -> bool:
    writer = _function_node(source, "write_validation")
    if writer is None:
        return False
    frame_inputs: list[ast.AST] = []
    for call in ast.walk(writer):
        if (
            isinstance(call, ast.Call)
            and _call_leaf_name(call) == "createDataFrame"
            and call.args
        ):
            value = call.args[0]
            if isinstance(value, ast.Name):
                value = _assigned_node(writer, value.id) or value
            frame_inputs.append(value)
    if not frame_inputs:
        return False
    for value in frame_inputs:
        if not isinstance(value, ast.ListComp):
            return False
        if not isinstance(value.elt, ast.Tuple) or len(value.elt.elts) < 3:
            return False
        if not _is_integral_or_none(value.elt.elts[2]):
            return False
    return True


def _is_partial_coverage_test(node: ast.AST) -> bool:
    if not isinstance(node, ast.Compare) or len(node.ops) != 1:
        return False
    left, right = node.left, node.comparators[0]
    operator = node.ops[0]
    return (
        isinstance(left, ast.Name)
        and left.id == "tested_rows"
        and isinstance(right, ast.Name)
        and right.id == "total_rows"
        and isinstance(operator, (ast.Lt, ast.NotEq))
    ) or (
        isinstance(left, ast.Name)
        and left.id == "total_rows"
        and isinstance(right, ast.Name)
        and right.id == "tested_rows"
        and isinstance(operator, ast.Gt)
    )


def _grain_checks_are_coverage_aware(source: str) -> tuple[bool, str]:
    counter = _function_node(source, "duplicate_key_count")
    status = _function_node(source, "grain_status")
    if counter is None or status is None:
        return False, "duplicate_key_count/grain_status helper missing"

    returns_counts = any(
        isinstance(node, ast.Return)
        and isinstance(node.value, ast.Tuple)
        and len(node.value.elts) == 3
        and {"tested_rows", "total_rows"} <= _names_in(node.value)
        for node in ast.walk(counter)
    )
    partial_is_not_pass = False
    for branch in ast.walk(status):
        if not isinstance(branch, ast.If) or not _is_partial_coverage_test(branch.test):
            continue
        values = {
            item.value.value
            for statement in branch.body
            for item in ast.walk(statement)
            if isinstance(item, ast.Return)
            and isinstance(item.value, ast.Constant)
            and isinstance(item.value.value, str)
        }
        partial_is_not_pass = bool(values) and "PASS" not in values

    tree = ast.parse(source)
    uniqueness_statuses: list[ast.AST] = []
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Tuple)
            and len(node.elts) >= 4
            and isinstance(node.elts[0], ast.Constant)
            and isinstance(node.elts[0].value, str)
            and node.elts[0].value.endswith("uniqueness")
        ):
            uniqueness_statuses.append(node.elts[3])
    callers_use_status = bool(uniqueness_statuses) and all(
        isinstance(value, ast.Call) and _call_leaf_name(value) == "grain_status"
        for value in uniqueness_statuses
    )
    detail = (
        f"returns_counts={returns_counts} partial_nonpass={partial_is_not_pass} "
        f"coverage_aware_statuses={sum(isinstance(value, ast.Call) and _call_leaf_name(value) == 'grain_status' for value in uniqueness_statuses)}"
        f"/{len(uniqueness_statuses)}"
    )
    return returns_counts and partial_is_not_pass and callers_use_status, detail


def _division(node: ast.AST) -> ast.BinOp | None:
    if isinstance(node, ast.IfExp):
        return _division(node.body)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        return node
    return None


def _positive_zero_gate(node: ast.AST, name: str) -> bool:
    for comparison in ast.walk(node):
        if not isinstance(comparison, ast.Compare) or len(comparison.ops) != 1:
            continue
        left, right = comparison.left, comparison.comparators[0]
        if (
            isinstance(left, ast.Name)
            and left.id == name
            and isinstance(right, ast.Constant)
            and right.value == 0
            and isinstance(comparison.ops[0], ast.Gt)
        ):
            return True
        if (
            isinstance(left, ast.Constant)
            and left.value == 0
            and isinstance(right, ast.Name)
            and right.id == name
            and isinstance(comparison.ops[0], ast.Lt)
        ):
            return True
    return False


def _rate_has_floor_gate(node: ast.AST, rate_name: str) -> bool:
    for comparison in ast.walk(node):
        if not isinstance(comparison, ast.Compare) or len(comparison.ops) != 1:
            continue
        left, right = comparison.left, comparison.comparators[0]
        operator = comparison.ops[0]
        if not (
            isinstance(left, ast.Name)
            and left.id == rate_name
            and isinstance(operator, (ast.Gt, ast.GtE))
        ):
            continue
        if isinstance(right, ast.Name) and "FLOOR" in right.id.upper():
            return True
        if (
            isinstance(right, ast.Constant)
            and isinstance(right.value, (int, float))
            and right.value > 0
        ):
            return True
    return False


def _coverage_gate_issues(source: str) -> tuple[list[str], int]:
    tree = ast.parse(source)
    rates_by_numerator: dict[str, set[str]] = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target = node.targets[0]
        division = _division(node.value)
        if not isinstance(target, ast.Name) or division is None:
            continue
        for numerator in _names_in(division.left):
            rates_by_numerator.setdefault(numerator, set()).add(target.id)

    coverage_metrics = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Tuple)
        and len(node.elts) >= 4
        and isinstance(node.elts[0], ast.Constant)
        and node.elts[0].value == "coverage"
    ]
    issues: list[str] = []
    checked = 0
    for metric in coverage_metrics:
        value = metric.elts[2]
        status = metric.elts[3]
        if (
            not isinstance(value, ast.Name)
            or value.id not in rates_by_numerator
            or not _positive_zero_gate(status, value.id)
        ):
            continue
        checked += 1
        companions = [
            candidate
            for candidate in coverage_metrics
            if candidate is not metric
            and any(
                rate_name in _names_in(candidate.elts[2])
                and _rate_has_floor_gate(candidate.elts[3], rate_name)
                for rate_name in rates_by_numerator[value.id]
            )
        ]
        if not companions:
            metric_name = (
                metric.elts[1].value
                if isinstance(metric.elts[1], ast.Constant)
                else value.id
            )
            issues.append(
                f"{metric_name}: > 0 gate has a rate but no reported floor gate"
            )
    return issues, checked


def _punctuation_normalizers(tree: ast.AST) -> set[str]:
    normalizers: set[str] = set()
    for function in ast.walk(tree):
        if not isinstance(function, ast.FunctionDef):
            continue
        for call in ast.walk(function):
            if (
                not isinstance(call, ast.Call)
                or _call_leaf_name(call) != "sub"
                or len(call.args) < 2
            ):
                continue
            pattern, replacement = call.args[:2]
            if (
                isinstance(pattern, ast.Constant)
                and isinstance(pattern.value, str)
                and "[^" in pattern.value
                and "0-9" in pattern.value
                and (
                    "A-Z" in pattern.value
                    or "a-z" in pattern.value
                    or "\\w" in pattern.value
                )
                and isinstance(replacement, ast.Constant)
                and replacement.value == ""
            ):
                normalizers.add(function.name)
    return normalizers


def _config_json_collections(tree: ast.AST) -> set[str]:
    collections: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target = node.targets[0]
        if (
            isinstance(target, ast.Name)
            and isinstance(node.value, ast.Call)
            and _call_leaf_name(node.value) == "loads"
            and node.value.args
            and "CONFIG" in _names_in(node.value.args[0])
        ):
            collections.add(target.id)
    return collections


def _place_lookup_issues(source: str) -> tuple[list[str], int]:
    tree = ast.parse(source)
    parents = {
        child: parent
        for parent in ast.walk(tree)
        for child in ast.iter_child_nodes(parent)
    }
    collections = _config_json_collections(tree)
    normalizers = _punctuation_normalizers(tree)
    empty_dicts = {
        target.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Assign)
        and isinstance(node.value, ast.Dict)
        and not node.value.keys
        for target in node.targets
        if isinstance(target, ast.Name)
    }

    writes: dict[str, list[ast.AST]] = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            if (
                not isinstance(target, ast.Subscript)
                or not isinstance(target.value, ast.Name)
                or target.value.id not in empty_dicts
            ):
                continue
            ancestor = parents.get(node)
            derived_from_config = False
            while ancestor is not None:
                if (
                    isinstance(ancestor, ast.For)
                    and collections & _names_in(ancestor.iter)
                ):
                    derived_from_config = True
                    break
                ancestor = parents.get(ancestor)
            if derived_from_config:
                writes.setdefault(target.value.id, []).append(target.slice)

    assignments: dict[str, list[ast.AST]] = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            if isinstance(target, ast.Name):
                assignments.setdefault(target.id, []).append(node.value)

    def normalized(node: ast.AST) -> bool:
        if _calls_function(node, normalizers):
            return True
        if isinstance(node, ast.Name):
            values = assignments.get(node.id, [])
            return bool(values) and all(_calls_function(value, normalizers) for value in values)
        return False

    issues: list[str] = []
    for dictionary, keys in writes.items():
        for key in keys:
            if not normalized(key):
                issues.append(f"{dictionary}: config-derived key is not normalized")
        lookups = [
            call
            for call in ast.walk(tree)
            if isinstance(call, ast.Call)
            and isinstance(call.func, ast.Attribute)
            and call.func.attr == "get"
            and isinstance(call.func.value, ast.Name)
            and call.func.value.id == dictionary
            and call.args
        ]
        if not lookups:
            issues.append(f"{dictionary}: no lookup found")
        for lookup in lookups:
            if not normalized(lookup.args[0]):
                issues.append(
                    f"{dictionary}:{lookup.lineno}: lookup key is not normalized"
                )
    return issues, len(writes)


def check_live_run_regressions(results: Results) -> None:
    """Structural gates for defect classes first exposed by a live Fabric run."""
    print("[10/10] Live-run defect classes remain structurally guarded")
    silver_path = (
        WORKSPACE_ROOT
        / "04 - Build Source-Separated Silver.Notebook"
        / "notebook-content.py"
    )
    synthea_path = (
        WORKSPACE_ROOT
        / "01 - Generate Synthea Data.Notebook"
        / "notebook-content.py"
    )
    silver = silver_path.read_text(encoding="utf-8")
    gold = GOLD_NOTEBOOK.read_text(encoding="utf-8")
    synthea = synthea_path.read_text(encoding="utf-8")

    states, classifier_branches = _directionality_classifier(silver)
    results.check(
        "directionality-classification-multistate",
        len(states) >= 3 and classifier_branches >= 2,
        f"states={sorted(states)} explicit_branches={classifier_branches}",
    )

    consumer_issues: list[str] = []
    consumer_count = 0
    for path in sorted(WORKSPACE_ROOT.glob("*.Notebook/notebook-content.py")):
        issues, count = _directionality_consumer_issues(
            path.read_text(encoding="utf-8"), states, path.parent.name
        )
        consumer_issues.extend(issues)
        consumer_count += count
    results.check(
        "directionality-consumers-exhaustive",
        bool(states) and consumer_count > 0 and not consumer_issues,
        "; ".join(consumer_issues) or f"{consumer_count} consumers over {len(states)} states",
    )

    results.check(
        "validation-metric-values-integral",
        _validation_writer_coerces_metric_values(gold),
        "write_validation must coerce metric_value to int before createDataFrame",
    )

    grain_ok, grain_detail = _grain_checks_are_coverage_aware(gold)
    results.check(
        "grain-uniqueness-coverage-aware",
        grain_ok,
        grain_detail,
    )

    coverage_issues, coverage_count = _coverage_gate_issues(gold)
    results.check(
        "coverage-gates-have-rate-floor",
        coverage_count > 0 and not coverage_issues,
        "; ".join(coverage_issues) or f"{coverage_count} numerator gate(s) checked",
    )

    place_issues, place_lookup_count = _place_lookup_issues(synthea)
    results.check(
        "config-place-keys-normalized",
        place_lookup_count > 0 and not place_issues,
        "; ".join(place_issues) or f"{place_lookup_count} lookup map(s) checked",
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
    check_live_run_regressions(results)

    print()
    if results.failures:
        print(f"FAILED {len(results.failures)} of {results.checks} checks")
        return 1
    print(f"OK {results.checks} checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
