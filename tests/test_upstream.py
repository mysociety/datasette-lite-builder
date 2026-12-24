from __future__ import annotations

import json
import os
import re
import sqlite3
from collections.abc import Iterator
from contextlib import closing
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import pytest
from playwright.sync_api import Dialog, Page, expect

from datasette_lite_builder.build import build_all, dir_from_theme


@pytest.fixture
def site(tmp_path: Path) -> Iterator[str]:
    handler = partial(SimpleHTTPRequestHandler, directory=str(tmp_path))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/explore/"
        finally:
            server.shutdown()
            thread.join()


@pytest.mark.browser
def test_mysoc_datapackage(page: Page, site: str, tmp_path: Path) -> None:
    output = tmp_path / "explore"
    build_all(output, dir_from_theme("mysoc"))
    with closing(sqlite3.connect(output / "places.sqlite")) as db:
        db.executescript("""
            create table towns(id integer primary key, name text);
            insert into towns values(1, 'Brighton');
            create table areas(id integer primary key);
        """)
    package = {
        "name": "places",
        "title": "Local places",
        "resources": [
            {
                "name": name,
                "title": name.title() + " title",
                "description": "<strong>Plain text</strong>",
                "custom": {
                    "dataset_order": index,
                    "datasette": {"extra_js_urls": ["unsafe.js"]},
                },
                "schema": {"fields": [{"name": "id", "description": "Identifier"}]},
            }
            for index, name in enumerate(["towns", "areas"])
        ],
    }
    (output / "datapackage.json").write_text(json.dumps(package))
    page.goto(site + "?url=places.sqlite&metadata=datapackage.json#/places")
    frame = page.frame_locator("#datasette")
    expect(frame.locator(".db-table h3 a")).to_have_text(
        ["Towns title", "Areas title"], timeout=90000
    )
    expect(frame.locator('link[href$="css/mysoc.css"]')).to_have_attribute(
        "href", site + "css/mysoc.css"
    )
    expect(frame.locator(".db-table").first).to_contain_text(
        "<strong>Plain text</strong>"
    )
    expect(frame.locator('script[src$="unsafe.js"]')).to_have_count(0)
    frame.get_by_text("Towns title", exact=True).click()
    expect(frame.locator("tbody")).to_contain_text("Brighton")
    expect(page).to_have_url(re.compile(r"#/places/towns$"))
    expect(frame.locator('script[src*="table.js"]')).to_have_count(1)
    result = frame.locator("body").evaluate("""async () => {
        const response = await fetch(location.pathname + '.csv');
        return await response.text();
    }""")
    assert "Brighton" in result
    expect(frame.locator(".ms-title")).to_have_text("Datasette Explorer")
    page.evaluate("location.hash = '/places/towns?id=1&name=Brighton'")
    conditions = frame.locator(".filter-row:has(.filter-value)")
    expect(conditions).to_have_count(3)

    for width in (1920, 390):
        page.set_viewport_size({"width": width, "height": 900})
        assert conditions.evaluate_all("""rows => rows.every((row, i) =>
            !i || row.getBoundingClientRect().top >= rows[i - 1].getBoundingClientRect().bottom
        )""")
        assert frame.locator("html").evaluate("el => el.scrollWidth <= el.clientWidth")
        assert frame.locator(".table-wrapper").evaluate(
            "el => el.clientWidth >= document.documentElement.clientWidth * 0.9"
        )
    page.set_viewport_size({"width": 1280, "height": 900})
    page.evaluate("location.hash = '/places'")
    expect(frame.locator(".db-table")).to_have_count(2)
    frame.locator("form.sql input[type=submit]").click()
    expect(page).to_have_url(re.compile(r"[?&]sql="))
    expect(frame.locator("body")).not_to_contain_text("Error 500")


@pytest.mark.browser
def test_import_relationships(page: Page, site: str, tmp_path: Path) -> None:
    output = tmp_path / "explore"
    build_all(output, dir_from_theme("default"))
    (output / "towns.csv").write_text("id,name,area_id\n1,Brighton,12\n")
    (output / "areas.json").write_text('[{"id":12,"name":"Sussex"}]')
    reference = {"resource": "areas", "fields": "id"}
    package = {
        "name": "places",
        "title": "Local places",
        "resources": [
            {"name": "areas", "schema": {"primaryKey": "id"}},
            {
                "name": "towns",
                "schema": {
                    "primaryKey": "id",
                    "foreignKeys": [{"fields": "area_id", "reference": reference}],
                },
            },
        ],
    }
    (output / "datapackage.json").write_text(json.dumps(package))
    page.goto(
        site + "?csv=towns.csv&json=areas.json&metadata=datapackage.json#/data/towns"
    )
    frame = page.frame_locator("#datasette")
    expect(page.locator("body.ready, #output:not(:empty)").first).to_be_attached(
        timeout=90000
    )
    assert not page.locator("#output").inner_text()
    expect(frame.locator('tbody a[href$="/data/areas/12"]').first).to_be_visible(
        timeout=15000
    )
    expect(frame.locator("tbody")).to_contain_text("Brighton")

    if output_path := os.environ.get("BROWSER_REQUIREMENTS"):
        worker = page.workers[0]
        worker.evaluate("""async () => {
            await pyodide.runPythonAsync("await prepare_import('parquet')");
        }""")
        packages = worker.evaluate("""() => pyodide.runPython(
            "sorted(d.name + '==' + d.version for d in importlib.metadata.distributions())"
        ).toJs()""")
        assert any(item.startswith("pyarrow==") for item in packages)
        assert any(item.startswith("datasette==") for item in packages)
        Path(output_path).write_text("\n".join(packages) + "\n")


@pytest.mark.browser
def test_mysoc_loading_screen(page: Page, site: str, tmp_path: Path) -> None:
    build_all(tmp_path / "explore", dir_from_theme("mysoc"))
    # Hold the page at startup without fetching external scripts or data.
    page.route(
        "**/*",
        lambda route: (
            route.continue_()
            if route.request.resource_type == "document"
            else route.abort()
        ),
    )
    page.goto(site + "?mysoc=example/places/2026")
    loading = page.locator("#loading-indicator")
    expect(loading).to_have_css("text-align", "center")
    expect(loading.locator("svg")).to_be_visible()
    expect(loading.locator("#repo-info")).to_have_text("example - places - 2026")
    expect(page.locator("#shell-header, #loading-note, #shell-footer")).to_have_count(0)
    expect(page.locator("#loading-logs")).to_be_hidden()


@pytest.mark.browser
def test_published_options(page: Page, site: str, tmp_path: Path) -> None:
    build_all(tmp_path / "explore", dir_from_theme("default"))
    for query in (
        "install=plugin",
        "sql=query.sql",
        "config=settings.yaml",
        "s.foo=1",
        "root=1",
        "sqlite=3",
        "ref=main",
        "repo=org/project",
        "url=https://example.org/public.db",
        "csv=../private.csv",
        "json=app/data.json",
        "metadata=theme.js",
        "parquet=bad.csv",
        "url=https://pages.mysociety.org/project/other/file.db",
    ):
        page.goto(site + "?" + query)
        expect(page.get_by_role("alert")).to_be_visible()
        assert not page.workers
    alerts: list[str] = []

    def answer(dialog: Dialog) -> None:
        if dialog.type == "prompt":
            dialog.accept("https://example.org/extra.csv")
        else:
            alerts.append(dialog.message)
            dialog.dismiss()

    page.on("dialog", answer)
    page.locator("#load-custom .csv-url").click(timeout=5000)
    assert alerts == ["Only published data files are allowed for csv."]
    build_all(tmp_path / "explore", dir_from_theme("mysoc"))
    page.goto(site + "?mysoc=repo/../latest")
    expect(page.get_by_role("alert")).to_contain_text("mySociety")
    assert not page.workers
