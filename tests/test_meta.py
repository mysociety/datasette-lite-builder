from __future__ import annotations

import tomllib
from pathlib import Path

import datasette_lite_builder as package


def test_version_in_workflow() -> None:
    """
    Check if the current version is mentioned in the changelog
    """
    package_init_version = package.__version__
    path = Path(__file__).resolve().parents[1] / "CHANGELOG.md"
    change_log = path.read_text()
    format = f"## [{package_init_version}]"
    assert format in change_log


def test_versions_are_in_sync() -> None:
    """
    Check that the package and project versions match.
    """

    path = Path(__file__).resolve().parents[1] / "pyproject.toml"
    pyproject = tomllib.loads(path.read_text(encoding="utf-8"))
    pyproject_version = pyproject["tool"]["poetry"]["version"]

    package_init_version = package.__version__

    assert package_init_version == pyproject_version
