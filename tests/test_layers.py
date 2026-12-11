"""Imports only point downward through the layers (architecture §2)."""

import ast
import sys
from pathlib import Path

from custom_components.ha_govee_led_ble.models.registry import MODELS

PACKAGE = Path(__file__).parents[1] / "custom_components" / "ha_govee_led_ble"
TESTS = Path(__file__).parent
# Lowest first; the integration root and studio/ are the HA layer, above them all.
LAYERS = ("protocol", "models", "runtime", "effects")
HA = len(LAYERS)
SHIPPED_SKUS = tuple(MODELS)
INTERNAL_PACKAGE = ("custom_components", "ha_govee_led_ble")


def _layer(parts: tuple[str, ...]) -> int:
    return LAYERS.index(parts[0]) if parts and parts[0] in LAYERS else HA


def _internal(parts: tuple[str, ...]) -> bool:
    if not parts:
        return False
    if parts[0] == "__root__":
        return True
    if parts[0] in {*LAYERS, "studio"}:
        return True
    return (PACKAGE / f"{parts[0]}.py").is_file() or (PACKAGE / parts[0] / "__init__.py").is_file()


def _resolved_imports(source: str, here: tuple[str, ...]) -> set[tuple[str, ...]]:
    found: set[tuple[str, ...]] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            for alias in node.names:
                parts = tuple(alias.name.split("."))
                if parts[: len(INTERNAL_PACKAGE)] == INTERNAL_PACKAGE:
                    parts = parts[len(INTERNAL_PACKAGE) :]
                found.add(parts or ("__root__",))
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = here[: len(here) - node.level + 1]
                module = (*base, *(node.module or "").split(".")) if node.module else base
            else:
                module = tuple((node.module or "").split("."))
                if module[: len(INTERNAL_PACKAGE)] == INTERNAL_PACKAGE:
                    module = module[len(INTERNAL_PACKAGE) :]
            if not module:
                found.update((*module, alias.name) for alias in node.names if alias.name != "*")
                if not node.names or all(alias.name == "*" for alias in node.names):
                    found.add(("__root__",))
            else:
                found.add(module)
    return found


def _source_imports(path: Path) -> set[tuple[str, ...]]:
    here = path.relative_to(PACKAGE).parent.parts
    return _resolved_imports(path.read_text(encoding="utf-8"), here)


SOURCES = sorted(p for p in PACKAGE.rglob("*.py") if "generated" not in p.parts)


def _upward_imports(source: tuple[str, ...], imports: set[tuple[str, ...]]) -> list[str]:
    own = _layer(source[:-1])
    return sorted(".".join(parts) for parts in imports if _internal(parts) and _layer(parts) > own)


def _upward(path: Path) -> list[str]:
    return _upward_imports(path.relative_to(PACKAGE).parts, _source_imports(path))


def test_imports_point_downward() -> None:
    upward = {str(path.relative_to(PACKAGE)): found for path in SOURCES if (found := _upward(path))}
    assert not upward, f"imports from a higher layer: {upward}"


def test_imports_into_integration_root_are_upward() -> None:
    source = ("runtime", "intents.py")
    for statement in (
        "from .. import defaults",
        "from custom_components.ha_govee_led_ble import defaults",
        "import custom_components.ha_govee_led_ble.defaults",
    ):
        imports = _resolved_imports(statement, ("runtime",))
        assert _upward_imports(source, imports) == ["defaults"]


def test_models_import_only_data_and_protocol_dependencies() -> None:
    model_files = [path for path in SOURCES if path.relative_to(PACKAGE).parts[0] == "models"]
    invalid: list[tuple[str, object]] = []
    for path in model_files:
        modules = _source_imports(path)
        relative = path.relative_to(PACKAGE)
        if len(relative.parts) == 3 and relative.name == "__init__.py":
            if modules != {("models", "vocab")}:
                invalid.append((str(relative), sorted(".".join(module) for module in modules)))
            continue
        invalid.extend(
            (str(relative), ".".join(module))
            for module in modules
            if module[0] not in sys.stdlib_module_names and module[0] not in {"models", "protocol"}
        )
    assert not invalid, f"models import outside stdlib, protocol or models: {invalid}"


def test_shipped_skus_live_only_in_model_tests() -> None:
    leaks = [
        (str(path.relative_to(TESTS)), line_number, sku)
        for path in TESTS.rglob("*.py")
        if path != Path(__file__) and "models" not in path.relative_to(TESTS).parts
        for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        for sku in SHIPPED_SKUS
        if sku.casefold() in line.casefold()
    ]
    leaks.extend(
        (str(path.relative_to(TESTS)), 0, sku)
        for path in TESTS.rglob("*")
        if path.is_file()
        and "fixtures" in path.relative_to(TESTS).parts
        and "models" not in path.relative_to(TESTS).parts
        for sku in SHIPPED_SKUS
        if sku.casefold() in path.name.casefold()
    )
    assert not leaks, f"shipped SKUs belong in tests/models: {leaks}"
