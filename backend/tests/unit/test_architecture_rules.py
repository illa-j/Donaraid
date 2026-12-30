import ast
from pathlib import Path

BACKEND_SRC = Path(__file__).resolve().parents[2] / "src"
SCHEMAS_ROOT = BACKEND_SRC / "adapters" / "schemas"


def _python_files(root: Path) -> list[Path]:
    return sorted(root.rglob("*.py"))


def _imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module)
    return modules


def _defined_bases(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    bases: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.ClassDef):
            continue
        for base in node.bases:
            if isinstance(base, ast.Name):
                bases.add(f"{node.name}:{base.id}")
            elif isinstance(base, ast.Attribute):
                bases.add(f"{node.name}:{base.attr}")
    return bases


def test_routes_do_not_define_pydantic_schemas() -> None:
    violations: list[str] = []
    for path in _python_files(BACKEND_SRC / "adapters" / "api" / "routes"):
        for definition in _defined_bases(path):
            name, base = definition.split(":")
            if base in {"ApiSchema", "BaseModel", "PartialUpdateSchema"}:
                violations.append(f"{path.relative_to(BACKEND_SRC)}:{name}")
    assert violations == []


def test_domain_and_ports_do_not_import_adapters() -> None:
    violations: list[str] = []
    for root in ("domain", "ports"):
        for path in _python_files(BACKEND_SRC / root):
            for module in _imported_modules(path):
                if module == "adapters" or module.startswith("adapters."):
                    violations.append(f"{path.relative_to(BACKEND_SRC)}:{module}")
    assert violations == []


def test_domain_and_ports_do_not_import_sqlalchemy() -> None:
    violations: list[str] = []
    for root in ("domain", "ports"):
        for path in _python_files(BACKEND_SRC / root):
            for module in _imported_modules(path):
                if module == "sqlalchemy" or module.startswith("sqlalchemy."):
                    violations.append(f"{path.relative_to(BACKEND_SRC)}:{module}")
    assert violations == []


def test_schemas_package_does_not_import_api_or_fastapi() -> None:
    violations: list[str] = []
    for path in _python_files(SCHEMAS_ROOT):
        for module in _imported_modules(path):
            if (
                module == "adapters.api"
                or module.startswith("adapters.api.")
                or module == "fastapi"
                or module.startswith("fastapi.")
            ):
                violations.append(f"{path.relative_to(BACKEND_SRC)}:{module}")
    assert violations == []


def test_common_schemas_do_not_import_other_schema_groups() -> None:
    forbidden = (
        "adapters.schemas.api",
        "adapters.schemas.providers",
        "adapters.schemas.realtime",
        "adapters.schemas.jobs",
    )
    violations: list[str] = []
    for path in _python_files(SCHEMAS_ROOT / "common"):
        for module in _imported_modules(path):
            if any(
                module == item or module.startswith(f"{item}.") for item in forbidden
            ):
                violations.append(f"{path.relative_to(BACKEND_SRC)}:{module}")
    assert violations == []


def test_api_schemas_do_not_import_provider_or_worker_schemas() -> None:
    forbidden = (
        "adapters.schemas.providers",
        "adapters.schemas.realtime",
        "adapters.schemas.jobs",
    )
    violations: list[str] = []
    for path in _python_files(SCHEMAS_ROOT / "api"):
        for module in _imported_modules(path):
            if any(
                module == item or module.startswith(f"{item}.") for item in forbidden
            ):
                violations.append(f"{path.relative_to(BACKEND_SRC)}:{module}")
    assert violations == []


def test_pydantic_models_live_in_schemas_package() -> None:
    violations: list[str] = []
    adapters_root = BACKEND_SRC / "adapters"
    for path in _python_files(adapters_root):
        if SCHEMAS_ROOT in path.parents:
            continue
        for definition in _defined_bases(path):
            name, base = definition.split(":")
            if base == "BaseModel":
                violations.append(f"{path.relative_to(BACKEND_SRC)}:{name}")
    assert violations == []
