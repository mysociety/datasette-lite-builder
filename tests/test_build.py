from __future__ import annotations

import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from datasette_lite_builder.__main__ import cli
from datasette_lite_builder.metadata import datapackage_to_metadata


@pytest.mark.parametrize("theme", ["default", "mysoc"])
def test_build_theme(tmp_path: Path, theme: str) -> None:
    result = CliRunner().invoke(
        cli, ["build", "--theme", theme, "--output-dir", str(tmp_path)]
    )
    assert result.exit_code == 0, result.output
    html = (tmp_path / "index.html").read_text()
    worker = (tmp_path / "webworker.js").read_text()
    assert "loadPyodide" in worker
    assert (tmp_path / "sw.js").is_file()
    assert 'data-datasette="0.65.7"' in html
    files = json.JSONDecoder().raw_decode(
        html.split("processedParams.config_static = ")[1]
    )[0]
    assert "-/static/table.js" not in files
    if theme == "mysoc":
        assert "dataset_order" in files["templates/database.html"]
        assert files["css/mysoc.css"]
        assert (tmp_path / "static/img/mysociety-logo.svg").is_file()
    else:
        assert "templates/database.html" not in files


def test_datapackage_metadata() -> None:
    metadata = datapackage_to_metadata(
        {
            "name": "councils",
            "custom": {"datasette": {"title": "Councils"}},
            "resources": [
                {
                    "name": "wards",
                    "title": "Wards",
                    "schema": {"fields": [{"name": "id", "description": "Ward ID"}]},
                    "custom": {"dataset_order": 2, "datasette": {"label_column": "id"}},
                }
            ],
        }
    )
    database = metadata["databases"]["councils"]
    assert database["title"] == "Councils"
    table = database["tables"]["wards"]
    assert table["dataset_order"] == 2
    assert table["label_column"] == "id"
    assert table["columns"] == {"id": "Ward ID"}


def test_custom_theme(tmp_path: Path) -> None:
    config = tmp_path / "config"
    templates = config / "templates"
    templates.mkdir(parents=True)
    (templates / "lite_index.html").write_text(
        '{% extends "base_lite_index.html" %}'
        "{% block above_loading %}<h1>Local explorer</h1>{% endblock %}"
    )
    (templates / "table.html").write_text("stable table")
    output = tmp_path / "site"
    result = CliRunner().invoke(
        cli,
        [
            "build",
            "--config-dir",
            str(config),
            "--output-dir",
            str(output),
        ],
    )
    assert result.exit_code == 0, result.output
    html = (output / "index.html").read_text()
    assert "<h1>Local explorer</h1>" in html
    assert "-/static/table.js" not in html
    assert "stable table" in html
    for name in (
        "shell.js",
        "sw.js",
        "metadata.js",
        "publishing.js",
        "webworker.js",
        "datasette-lite-LICENSE.txt",
    ):
        assert (output / name).is_file()
