from __future__ import annotations

import time
from collections.abc import Iterator
from http.client import HTTPConnection

import pytest
from playwright.sync_api import Browser, Page, expect

from datasette_lite_builder.build import dir_from_theme
from datasette_lite_builder.serve import Rebuilder

pytestmark = pytest.mark.browser


@pytest.fixture(scope="module")
def static_server(tmp_path_factory: pytest.TempPathFactory) -> Iterator[None]:
    preview = Rebuilder(
        serve_path=tmp_path_factory.mktemp("site"),
        customization_path=dir_from_theme("default"),
        port=8123,
        watch_folders=[],
    )
    preview.rebuild()
    preview.start_server()
    try:
        for _ in range(50):
            conn = HTTPConnection("localhost", preview.port, timeout=2)
            try:
                conn.request("HEAD", "/")
                if conn.getresponse().status == 200:
                    break
            except ConnectionRefusedError:
                time.sleep(0.1)
            finally:
                conn.close()
        else:
            raise RuntimeError("Failed to start preview server")
        yield
    finally:
        preview.stop_server()


@pytest.fixture(scope="module")
def dslite(static_server: None, browser: Browser) -> Page:
    page = browser.new_page()
    page.goto("http://localhost:8123/")
    loading = page.locator("#loading-indicator")
    expect(loading).to_have_css("display", "block")
    # Give it up to 60s to finish loading
    expect(loading).to_have_css("display", "none", timeout=60 * 1000)
    return page


def test_initial_load(dslite: Page) -> None:
    expect(dslite.locator("#loading-indicator")).to_have_css("display", "none")


def test_has_two_databases(dslite: Page) -> None:
    frame = dslite.frame_locator("#datasette")
    expect(frame.locator("h2")).to_have_text(["fixtures", "content"])


def test_navigate_to_database(dslite: Page) -> None:
    frame = dslite.frame_locator("#datasette")
    frame.locator("h2 a").first.click()
    expect(dslite).to_have_title("fixtures")
    editor = frame.locator(".CodeMirror")
    editor.click()
    editor.press("ControlOrMeta+a")
    dslite.keyboard.insert_text("SELECT * FROM no_primary_key limit 1")
    frame.locator("form.sql input[type=submit]").click()
    expect(dslite).to_have_title("fixtures: SELECT * FROM no_primary_key limit 1")
    table = frame.locator("table.rows-and-columns")
    expect(table.locator("th")).to_have_text(["content", "a", "b", "c"])
    expect(table.locator("td")).to_have_text(["1", "a1", "b1", "c1"])
