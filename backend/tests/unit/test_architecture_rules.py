import ast
from pathlib import Path

BACKEND_SRC = Path(__file__).resolve().parents[2] / "src"
SCHEMAS_ROOT = BACKEND_SRC / "adapters" / "api" / "schemas"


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


def test_domain_and_ports_do_not_import_adapters_except_container() -> None:
    violations: list[str] = []
    container_root = BACKEND_SRC / "domain" / "container"
    for root in ("domain", "ports"):
        for path in _python_files(BACKEND_SRC / root):
            if container_root in path.parents:
                continue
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
            imports_other_api = module.startswith(
                "adapters.api."
            ) and not module.startswith("adapters.api.schemas")
            if (
                module == "adapters.api"
                or imports_other_api
                or module == "fastapi"
                or module.startswith("fastapi.")
            ):
                violations.append(f"{path.relative_to(BACKEND_SRC)}:{module}")
    assert violations == []


def test_common_schemas_do_not_import_other_schema_groups() -> None:
    forbidden = (
        "adapters.api.schemas.api",
        "adapters.runpod.schemas",
        "adapters.api.schemas.realtime",
        "adapters.api.schemas.jobs",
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
        "adapters.runpod.schemas",
        "adapters.api.schemas.realtime",
        "adapters.api.schemas.jobs",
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
    runpod_schemas = adapters_root / "runpod" / "schemas.py"
    for path in _python_files(adapters_root):
        if SCHEMAS_ROOT in path.parents or path == runpod_schemas:
            continue
        for definition in _defined_bases(path):
            name, base = definition.split(":")
            if base == "BaseModel":
                violations.append(f"{path.relative_to(BACKEND_SRC)}:{name}")
    assert violations == []


def _module_top_level_names(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: list[str] = []
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    names.append(target.id)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            names.append(node.target.id)
    return names


def _classes_with_dataclass(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    classes: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.ClassDef):
            continue
        if any(
            (isinstance(decorator, ast.Name) and decorator.id == "dataclass")
            or (isinstance(decorator, ast.Attribute) and decorator.attr == "dataclass")
            for decorator in node.decorator_list
        ):
            classes.append(node.name)
    return classes


def test_domain_root_has_no_loose_modules() -> None:
    root_modules = sorted(path.name for path in (BACKEND_SRC / "domain").glob("*.py"))
    assert root_modules == ["__init__.py"]


def test_domain_services_contain_only_service_classes() -> None:
    violations: list[str] = []
    for path in _python_files(BACKEND_SRC / "domain" / "services"):
        if path.name == "__init__.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                violations.append(
                    f"{path.relative_to(BACKEND_SRC)}:function:{node.name}"
                )
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and (
                        target.id.isupper()
                        or (
                            target.id.startswith("_") and target.id.strip("_").isupper()
                        )
                    ):
                        violations.append(
                            f"{path.relative_to(BACKEND_SRC)}:constant:{target.id}"
                        )
            elif (
                isinstance(node, ast.AnnAssign)
                and isinstance(node.target, ast.Name)
                and (
                    node.target.id.isupper()
                    or (
                        node.target.id.startswith("_")
                        and node.target.id.strip("_").isupper()
                    )
                )
            ):
                violations.append(
                    f"{path.relative_to(BACKEND_SRC)}:constant:{node.target.id}"
                )
        for class_name in _classes_with_dataclass(path):
            violations.append(f"{path.relative_to(BACKEND_SRC)}:dataclass:{class_name}")
    assert violations == []


def test_ports_services_contain_only_interfaces() -> None:
    violations: list[str] = []
    for path in _python_files(BACKEND_SRC / "ports" / "services"):
        if path.name == "__init__.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                violations.append(
                    f"{path.relative_to(BACKEND_SRC)}:function:{node.name}"
                )
        for class_name in _classes_with_dataclass(path):
            violations.append(f"{path.relative_to(BACKEND_SRC)}:dataclass:{class_name}")
    assert violations == []


def test_domain_validators_do_not_depend_on_ports_or_adapters() -> None:
    violations: list[str] = []
    for path in _python_files(BACKEND_SRC / "domain" / "validators"):
        for module in _imported_modules(path):
            if (
                module == "adapters"
                or module.startswith("adapters.")
                or module == "ports"
                or module.startswith("ports.")
            ):
                violations.append(f"{path.relative_to(BACKEND_SRC)}:{module}")
    assert violations == []


def test_backend_artifact_contract_matches_worker_handler() -> None:
    from domain.policies.generation_artifacts import GENERATION_ARTIFACTS

    handler_path = (
        BACKEND_SRC.parents[1] / "infra" / "comfyui" / "worker" / "handler.py"
    )
    tree = ast.parse(handler_path.read_text(encoding="utf-8"))
    worker_values: dict[str, object] = {}
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id in {
                "ARTIFACT_FILENAMES",
                "ARTIFACT_CONTENT_TYPES",
            }:
                worker_values[target.id] = ast.literal_eval(node.value)
    filenames = worker_values["ARTIFACT_FILENAMES"]
    content_types = worker_values["ARTIFACT_CONTENT_TYPES"]
    assert isinstance(filenames, dict)
    assert isinstance(content_types, dict)
    assert set(filenames) == set(GENERATION_ARTIFACTS)
    assert set(content_types) == set(GENERATION_ARTIFACTS)
    for name, spec in GENERATION_ARTIFACTS.items():
        assert filenames[name] == spec.filename
        assert content_types[name] == spec.content_type


def _adapter_python_files() -> list[Path]:
    return _python_files(BACKEND_SRC / "adapters")


def test_adapters_do_not_define_interfaces_or_protocols() -> None:
    violations: list[str] = []
    for path in _adapter_python_files():
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.ImportFrom)
                and node.module == "typing"
                and any(alias.name == "Protocol" for alias in node.names)
            ):
                violations.append(f"{path.relative_to(BACKEND_SRC)}:imports Protocol")
            if not isinstance(node, ast.ClassDef):
                continue
            bases = {
                base.id if isinstance(base, ast.Name) else base.attr
                for base in node.bases
                if isinstance(base, (ast.Name, ast.Attribute))
            }
            if bases & {"Protocol", "ABC"} or node.name.endswith(
                ("Protocol", "Interface")
            ):
                violations.append(
                    f"{path.relative_to(BACKEND_SRC)}:interface:{node.name}"
                )
    assert violations == []


def test_api_dependencies_do_not_implement_adapters_or_keep_protocols() -> None:
    violations: list[str] = []
    for path in _python_files(BACKEND_SRC / "adapters" / "api" / "dependencies"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                violations.append(f"{path.relative_to(BACKEND_SRC)}:class:{node.name}")
    assert violations == []


def test_public_routes_delegate_websocket_session() -> None:
    public_source = (
        BACKEND_SRC / "adapters" / "api" / "routes" / "public.py"
    ).read_text(encoding="utf-8")
    assert "_active_overlay_sockets" not in public_source
    assert "def _websocket_reader" not in public_source
    assert "serve_public_overlay_websocket" in public_source


def test_schema_field_validators_delegate_to_domain() -> None:
    source = (
        BACKEND_SRC
        / "adapters"
        / "api"
        / "schemas"
        / "common"
        / "fields"
        / "validators.py"
    ).read_text(encoding="utf-8")
    assert "_EMAIL_" not in source
    assert "_CONTROL_CHARS" not in source
    assert "TextValidator" in source


def test_arq_integration_lives_in_a_single_adapter_package() -> None:
    adapters = BACKEND_SRC / "adapters"
    assert not (adapters / "queue").exists()
    assert not (adapters / "worker").exists()
    for filename in ("main.py", "queue.py", "tasks.py", "config.py", "constants.py"):
        assert (adapters / "arq" / filename).is_file()
    assert not (adapters / "arq" / "payment_recovery.py").exists()


def test_adapters_are_only_technology_packages() -> None:
    adapters = BACKEND_SRC / "adapters"
    actual = {
        path.name
        for path in adapters.iterdir()
        if path.is_dir() and path.name != "__pycache__"
    }
    assert actual == {
        "api",
        "arq",
        "bot",
        "database",
        "images",
        "oauth",
        "passwords",
        "payments",
        "redis",
        "runpod",
        "settings",
        "storage",
        "tokens",
    }
    assert not (BACKEND_SRC / "adapters" / "container").exists()
    assert not (BACKEND_SRC / "adapters" / "schemas").exists()
    assert not (BACKEND_SRC / "adapters" / "realtime").exists()
    assert not (BACKEND_SRC / "adapters" / "security").exists()


def test_src_contains_only_adapters_domain_and_ports() -> None:
    actual = {
        path.name
        for path in BACKEND_SRC.iterdir()
        if path.is_dir() and path.name != "__pycache__"
    }
    assert actual == {"adapters", "domain", "ports"}


def test_composition_root_lives_in_domain_container() -> None:
    assert (BACKEND_SRC / "domain" / "container" / "factory.py").is_file()
    assert (BACKEND_SRC / "domain" / "container" / "bot.py").is_file()
    assert (BACKEND_SRC / "domain" / "container" / "models.py").is_file()
    assert not (BACKEND_SRC / "container").exists()
    assert not (BACKEND_SRC / "config").exists()
    assert not (BACKEND_SRC / "adapters" / "bot" / "container").exists()
