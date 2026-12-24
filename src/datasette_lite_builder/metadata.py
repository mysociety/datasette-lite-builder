from __future__ import annotations

import re
from html import escape
from typing import Any, NamedTuple
from urllib.parse import urlsplit


class Relationships(NamedTuple):
    primary_keys: list[str]
    foreign_keys: list[str]


def field_names(value: str | list[str]) -> list[str]:
    """
    Frictionless accepts either a column name or a list of names.
    """
    return [value] if isinstance(value, str) else value


def datapackage_keys(package: dict[str, Any], imported: set[str]) -> Relationships:
    """
    Build Lite options only for tables imported into data.db in this session.
    """
    primary: list[str] = []
    foreign: list[str] = []
    for resource in package["resources"]:
        table = resource["name"]
        if table not in imported:
            continue
        schema = resource.get("schema", {})
        keys = field_names(schema.get("primaryKey", []))
        if keys:
            primary.append(f"{table}.{','.join(keys)}")
        for key in schema.get("foreignKeys", []):
            reference = key["reference"]
            target = reference.get("resource") or table
            sources = field_names(key["fields"])
            targets = field_names(reference["fields"])
            if target in imported and len(sources) == len(targets) == 1:
                foreign.append(f"{table}.{sources[0]}:{target}.{targets[0]}")
    return Relationships(primary, foreign)


def description_markup(value: str) -> str:
    """
    Escape all markup, then restore only literal formatting tags without attributes.
    """
    return re.sub(
        r"&lt;(/?(?:strong|em|b|i|code|p|ul|ol|li)|br)&gt;",
        r"<\1>",
        escape(value),
    )


def published_metadata(
    source: dict[str, Any], level: str = "instance"
) -> dict[str, Any]:
    """
    Accept display metadata only. Limit nesting to the Datasette metadata structure.
    """
    result: dict[str, Any] = {}
    for key in ("title", "description", "license", "source", "about", "label_column"):
        if isinstance(source.get(key), str):
            result[key] = source[key]
    for key in ("license_url", "source_url", "about_url"):
        url = source.get(key)
        if not isinstance(url, str) or not url.startswith(("https://", "http://")):
            continue
        try:
            parsed = urlsplit(url)
            if parsed.hostname and parsed.username is None and "\\" not in url:
                result[key] = url
        except ValueError:
            continue
    if isinstance(source.get("description_html"), str):
        result["description_html"] = description_markup(source["description_html"])
    if level == "table":
        if isinstance(source.get("dataset_order"), int):
            result["dataset_order"] = source["dataset_order"]
        if isinstance(source.get("columns"), dict):
            result["columns"] = {
                name: text
                for name, text in source["columns"].items()
                if isinstance(name, str) and isinstance(text, str)
            }
    else:
        child = "database" if level == "instance" else "table"
        key = child + "s"
        if isinstance(source.get(key), dict):
            result[key] = {
                name: published_metadata(item, child)
                for name, item in source[key].items()
                if isinstance(name, str) and isinstance(item, dict)
            }
    return result


def datapackage_to_metadata(
    datapackage: dict[str, Any], database_name: str | None = None
) -> dict[str, Any]:
    """
    Convert a Frictionless datapackage to Datasette metadata.
    """
    metadata: dict[str, Any] = {
        "title": datapackage.get("title"),
        "description": datapackage.get("description"),
    }
    for licence in datapackage.get("licenses", []):
        metadata["license"] = licence.get("name")
        metadata["license_url"] = licence.get("path")
        break

    tables = {}
    for resource in datapackage["resources"]:
        custom = resource.get("custom", {})
        table = {
            "title": resource.get("title", resource["name"]),
            "description": resource.get("description", ""),
            "columns": {
                column["name"]: column["description"]
                for column in resource.get("schema", {}).get("fields", [])
                if "description" in column
            },
        }
        if "dataset_order" in custom:
            table["dataset_order"] = custom["dataset_order"]
        table.update(custom.get("datasette", {}))
        tables[resource["name"]] = table

    database = {
        "title": datapackage.get("title"),
        "description": datapackage.get("description"),
        "tables": tables,
    }
    database.update(datapackage.get("custom", {}).get("datasette", {}))
    metadata["databases"] = {database_name or datapackage["name"]: database}
    return published_metadata(metadata)
