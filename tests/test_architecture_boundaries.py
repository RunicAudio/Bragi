# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Regression tests for Bragi's high-level architecture boundaries."""

import ast
from pathlib import Path

import pytest


SOURCE_ROOT = Path(__file__).resolve().parents[1] / "src"


def _python_files(package: str) -> list[Path]:
    """Return Python source files beneath one production package."""
    return sorted((SOURCE_ROOT / package).rglob("*.py"))


def _imported_modules(path: Path) -> set[str]:
    """Collect absolute module names imported by a Python source file."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    modules: set[str] = set()

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            modules.add(node.module)

    return modules


def _imports_package(module: str, package: str) -> bool:
    return module == package or module.startswith(f"{package}.")


@pytest.mark.parametrize(
    "forbidden_package",
    ["core", "dsp", "storage", "ui"],
)
def test_domain_does_not_depend_on_application_or_infrastructure(
    forbidden_package: str,
) -> None:
    """Domain rules and data remain independent of outer application layers."""
    violations = [
        f"{path.relative_to(SOURCE_ROOT)} imports {module}"
        for path in _python_files("domain")
        for module in _imported_modules(path)
        if _imports_package(module, forbidden_package)
    ]

    assert not violations, "\n".join(violations)


@pytest.mark.parametrize("forbidden_package", ["core", "storage", "ui"])
def test_dsp_does_not_depend_on_application_or_storage(
    forbidden_package: str,
) -> None:
    """DSP consumes domain types and injected callbacks, not application state."""
    violations = [
        f"{path.relative_to(SOURCE_ROOT)} imports {module}"
        for path in _python_files("dsp")
        for module in _imported_modules(path)
        if _imports_package(module, forbidden_package)
    ]

    assert not violations, "\n".join(violations)


def test_ui_does_not_import_storage_implementation() -> None:
    """Views must use application-facing persistence contracts."""
    violations = [
        f"{path.relative_to(SOURCE_ROOT)} imports {module}"
        for path in _python_files("ui")
        for module in _imported_modules(path)
        if _imports_package(module, "storage")
    ]

    assert not violations, "\n".join(violations)


@pytest.mark.parametrize(
    "module_name",
    [
        "core/persistence_ports.py",
        "core/progression_service.py",
        "core/player_management_service.py",
    ],
)
def test_core_contracts_and_services_do_not_depend_on_storage(
    module_name: str,
) -> None:
    """Core ports and extracted services remain storage-implementation agnostic."""
    path = SOURCE_ROOT / module_name
    violations = [
        module
        for module in _imported_modules(path)
        if _imports_package(module, "storage")
    ]

    assert not violations, f"{module_name} imports storage modules: {violations}"


def test_database_manager_import_remains_outside_ui_and_dsp() -> None:
    """Guard the completed DSP/UI decoupling from DatabaseManager."""
    violations = []
    for package in ("dsp", "ui"):
        for path in _python_files(package):
            for module in _imported_modules(path):
                if module == "storage.db_manager":
                    violations.append(
                        f"{path.relative_to(SOURCE_ROOT)} imports {module}"
                    )

    assert not violations, "\n".join(violations)
