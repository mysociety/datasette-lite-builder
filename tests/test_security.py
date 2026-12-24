from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from datasette_lite_builder.build import build_all, dir_from_theme
from datasette_lite_builder.metadata import datapackage_to_metadata, published_metadata
from datasette_lite_builder.serve import serve_directory


def test_display_metadata() -> None:
    metadata = published_metadata(
        {
            "description": "<b>plain</b>",
            "description_html": '<strong>title</strong><img src="photo"><em class="x">',
            "license_url": "https://example.org/license",
            "source_url": "javascript:void(0)",
            "about_url": "https://user@example.org/",
            "extra_js_urls": ["script.js"],
            "extra_css_urls": ["style.css"],
            "databases": {"db": {"queries": {"write": {}}, "title": "Database"}},
        }
    )
    assert metadata == {
        "description": "<b>plain</b>",
        "description_html": "<strong>title</strong>&lt;img src=&quot;photo&quot;&gt;&lt;em class=&quot;x&quot;&gt;",
        "license_url": "https://example.org/license",
        "databases": {"db": {"title": "Database"}},
    }


def test_datapackage_overrides() -> None:
    metadata = datapackage_to_metadata(
        {
            "name": "db",
            "custom": {"datasette": {"extra_js_urls": ["script.js"]}},
            "resources": [
                {
                    "name": "places",
                    "custom": {
                        "datasette": {
                            "extra_css_urls": ["style.css"],
                            "description_html": "<em>places</em><script>",
                        }
                    },
                }
            ],
        }
    )
    database = metadata["databases"]["db"]
    assert "extra_js_urls" not in database
    table = database["tables"]["places"]
    assert "extra_css_urls" not in table
    assert table["description_html"] == "<em>places</em>&lt;script&gt;"


def test_private_files_excluded(tmp_path: Path) -> None:
    config = tmp_path / "config"
    site = tmp_path / "site"
    for name in (
        ".env",
        ".git/config",
        ".private/file.css",
        "static/.hidden.js",
        "static/token.json",
        "static/key.pem",
        "templates/key.txt",
    ):
        path = config / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("private-marker")
    (config / "static/link.js").symlink_to(config / ".env")
    (config / "static/linked").symlink_to(config / ".private")
    (config / "static/image.png").write_bytes(b"image")
    build_all(site, config)
    assert list((site / "static").iterdir()) == [site / "static/image.png"]
    assert "private-marker" not in (site / "index.html").read_text()
    assert not (site / ".private").exists()
    with pytest.raises(ValueError):
        dir_from_theme("../mysoc")


def test_loopback_preview(tmp_path: Path) -> None:
    with patch("datasette_lite_builder.serve.HTTPServer") as server:
        serve_directory(4000, tmp_path)
        assert server.call_args.args[0] == ("127.0.0.1", 4000)
