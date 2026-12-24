from __future__ import annotations

import json
import shutil
from collections.abc import Iterator
from pathlib import Path

import jinja2

DATASETTE_VERSION = "0.65.7"
template_path = Path(__file__).parent / "jinja_templates"
upstream_path = template_path / "upstream"


def dir_from_theme(theme: str) -> Path:
    """
    themes live in the datasette_lite_builder dir, under themes
    """
    current_dir = Path(__file__).parent
    if theme not in {"default", "mysoc"}:
        raise ValueError(f"Unknown theme: {theme}")
    theme_dir = current_dir / "themes" / theme
    if not theme_dir.exists():
        raise ValueError(f"Theme {theme} not found in {theme_dir}")
    return theme_dir


def build_webworker(dest_path: Path) -> None:
    metadata = Path(__file__).with_name("metadata.py").read_text()
    for name in ("shell.js", "sw.js", "webworker.js"):
        shutil.copyfile(upstream_path / name, dest_path / name)
    shutil.copyfile(template_path / "publishing.js", dest_path / "publishing.js")
    shutil.copyfile(upstream_path / "LICENSE", dest_path / "datasette-lite-LICENSE.txt")
    (dest_path / "metadata.js").write_text(f"export default {json.dumps(metadata)};")


PUBLIC_ASSETS = {
    ".avif",
    ".css",
    ".gif",
    ".html",
    ".ico",
    ".jpeg",
    ".jpg",
    ".js",
    ".mjs",
    ".otf",
    ".png",
    ".svg",
    ".ttf",
    ".webp",
    ".woff",
    ".woff2",
}


def public_files(directory: Path) -> Iterator[Path]:
    """
    Walk the theme without following links or collecting hidden files.
    """
    if directory.is_symlink():
        raise ValueError("Theme directories cannot be symbolic links")
    for path in directory.iterdir():
        if path.name.startswith(".") or path.is_symlink():
            continue
        if path.is_dir():
            yield from public_files(path)
        elif path.is_file():
            yield path


def build_theme_files(dest_path: Path, theme: Path) -> dict[str, str]:
    """
    Embed text templates and styles, and copy only public asset types.
    """
    embedded: dict[str, str] = {}
    for path in public_files(theme):
        relative = path.relative_to(theme)
        suffix = path.suffix.lower()
        if relative.parts[0] == "static":
            if suffix in PUBLIC_ASSETS:
                target = dest_path / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, target)
        elif relative.parts[0] == "templates" and suffix in {
            ".html",
            ".jinja",
            ".jinja2",
        }:
            embedded[relative.as_posix()] = path.read_text()
        elif suffix == ".css":
            target = dest_path / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
            embedded[relative.as_posix()] = path.read_text()
    return embedded


def build_index(dest_path: Path, customisation_path: Path) -> None:
    custom_files = build_theme_files(dest_path, customisation_path)
    search_paths = [upstream_path, template_path]
    theme_templates = {
        name.removeprefix("templates/"): text
        for name, text in custom_files.items()
        if name.startswith("templates/")
    }
    env = jinja2.Environment(
        loader=jinja2.ChoiceLoader(
            [jinja2.FileSystemLoader(search_paths), jinja2.DictLoader(theme_templates)]
        )
    )
    index_template = env.select_template(["lite_index.html", "base_lite_index.html"])

    context = {
        "config_static": custom_files,
        "datasette_version": DATASETTE_VERSION,
    }

    result = index_template.render(context)
    (dest_path / "index.html").write_text(result)


def build_all(dest_path: Path, customisation_path: Path) -> None:
    if dest_path.resolve().is_relative_to(customisation_path.resolve()):
        raise ValueError("Build outside the theme directory")
    dest_path.mkdir(parents=True, exist_ok=True)
    build_webworker(dest_path)
    build_index(dest_path, customisation_path)
