from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = Path("script/update-upstream")
OUTPUT = Path("src/datasette_lite_builder/jinja_templates/upstream")


def run_update(root: Path, option: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(root / SCRIPT), option],
        cwd=root,
        check=False,
        capture_output=True,
        text=True,
    )


def test_packaged_files_match_patches() -> None:
    result = run_update(ROOT, "--check")
    assert result.returncode == 0, result.stderr


def test_patch_workflow(tmp_path: Path) -> None:
    (tmp_path / SCRIPT.parent).mkdir()
    shutil.copyfile(ROOT / SCRIPT, tmp_path / SCRIPT)
    shutil.copytree(ROOT / "upstream", tmp_path / "upstream")
    shutil.copytree(ROOT / OUTPUT, tmp_path / OUTPUT)

    shell = tmp_path / OUTPUT / "shell.js"
    edited = shell.read_bytes() + b"// local change\n"
    shell.write_bytes(edited)
    result = run_update(tmp_path, "--check")
    assert result.returncode != 0
    assert "shell.js" in result.stderr
    assert shell.read_bytes() == edited

    assert run_update(tmp_path, "--refresh-patches").returncode == 0
    shell.unlink()
    assert run_update(tmp_path, "--apply").returncode == 0
    assert shell.read_bytes() == edited

    # A conflict in the last patch must leave even the first file untouched.
    original = tmp_path / "upstream/original"
    (original / "sw.js").write_bytes(b"// new upstream\n")
    (original / "webworker.js").write_text("// incompatible worker\n")
    result = run_update(tmp_path, "--apply")
    assert result.returncode != 0
    assert shell.read_bytes() == edited
    assert (tmp_path / OUTPUT / "sw.js").read_bytes() == (
        ROOT / OUTPUT / "sw.js"
    ).read_bytes()
