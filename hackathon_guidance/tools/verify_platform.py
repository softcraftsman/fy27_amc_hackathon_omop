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
    print("[1/7] JSON definitions parse")
    count = 0
    for path in iter_files(REPO_ROOT, ".json"):
        count += 1
        try:
            json.loads(path.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError as error:
            results.check("json-parse", False, f"{path.relative_to(REPO_ROOT)}: {error}")
    results.check("json-parse", True, f"({count} files)")


def check_python_parses(results: Results) -> None:
    print("[2/7] Python sources parse")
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


def check_generator_determinism(results: Results) -> None:
    """Regenerating with default bindings must not change tracked artifacts."""
    print("[3/7] Generator is deterministic and matches checked-in artifacts")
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


def _alias_of(node: ast.AST) -> str | None:
    """Return the column name produced by a select() argument, if knowable."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.Call):
        func = node.func
        if isinstance(func, ast.Attribute) and func.attr in {"alias", "name"}:
            if node.args and isinstance(node.args[0], ast.Constant):
                value = node.args[0].value
                if isinstance(value, str):
                    return value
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
    print("[4/7] Gold notebook columns match semantic model declarations")
    notebook_schemas = extract_notebook_schemas(
        GOLD_NOTEBOOK.read_text(encoding="utf-8")
    )
    declared = generator.TABLES
    compared = 0
    for table_name, (_schema, columns) in declared.items():
        expected = [name for name, _type in columns]
        actual = notebook_schemas.get(table_name)
        if actual is None:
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
        compared >= 10,
        f"compared {compared} tables against the notebook",
    )


def check_value_sets(results: Results) -> None:
    """Every declared variable must be overridden explicitly in every value set."""
    print("[5/7] Variable Library value sets are complete and well typed")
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


def check_tmdl_sanity(results: Results) -> None:
    """Each TMDL table declares exactly one key column."""
    print("[6/7] TMDL tables declare exactly one key column")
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
    print("[7/7] No stray tenant identifiers or foreign absolute paths")
    default_values = set(generator.DEFAULT_TARGET.values())
    guid_pattern = re.compile(
        r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
        r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b"
    )
    windows_path = re.compile(r"[A-Za-z]:\\\\?Users\\\\?[A-Za-z0-9._-]+")

    tracked_defaults = {
        generator.DEFAULT_TARGET["source_workspace_id"],
        generator.DEFAULT_TARGET["gold_lakehouse_id"],
    }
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

    # Tenant GUIDs may only appear as generator defaults or inside /modeling,
    # which is regenerated from those defaults.
    stray: list[str] = []
    for suffix in (".py", ".js", ".md"):
        for path in iter_files(REPO_ROOT, suffix):
            if path == GENERATOR:
                continue
            relative = path.relative_to(REPO_ROOT).as_posix()
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            for match in guid_pattern.finditer(text):
                if match.group(0) in tracked_defaults:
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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    results = Results(args.verbose)
    generator = load_generator_module()

    check_json_parses(results)
    check_python_parses(results)
    check_generator_determinism(results)
    check_gold_schema_contract(results, generator)
    check_value_sets(results)
    check_tmdl_sanity(results)
    check_portability(results, generator)

    print()
    if results.failures:
        print(f"FAILED {len(results.failures)} of {results.checks} checks")
        return 1
    print(f"OK {results.checks} checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
