# Upgrading Datasette Lite Builder

## Move the builder to Python 3.11 or later

Existing static sites can stay online during the upgrade. Keep a copy of the
published directory, including any theme assets. Install Python 3.11 or newer
and Poetry 2, then run these commands from the repository root. Substitute
your installed interpreter for `python3.11` if needed.

```sh
poetry env use python3.11
poetry install
poetry run pytest -m "not browser"
poetry run playwright install --with-deps chromium
poetry run pytest -m browser
poetry run python -m datasette_lite_builder build --theme mysoc --output-dir _preview
poetry run python -m datasette_lite_builder serve --theme mysoc
```

Open http://localhost:4000/ and check a URL from your deployed site. For a
custom theme use the same `--config-dir` as production. The composite Action
selects Python 3.11 itself. Remove any `--runtime` argument from scripts
and any `runtime` input from Action workflows. Consumers pinned to a
previous revision need to update their Action reference after release.

Publish the complete new directory together. Purge cached copies of
`index.html` and `webworker.js` together. To roll back, restore the previous
directory and Action reference. The previous worker resolved Datasette at
page load, so restoring it does not guarantee the same dependency versions.

## Browser architecture

The builder renders Datasette Lite from Jinja templates. Poetry controls
the builder. The generated worker installs [Datasette 0.65.7](https://pypi.org/project/datasette/0.65.7/)
in the browser. Transitive dependencies can still change between visits.

Compared with [Datasette Lite at 0373dce, 20 December 2026](https://github.com/simonw/datasette-lite/tree/0373dce726a4d9a7654108288ecc3f5cb1e31497):

| Area | Retired classic runtime | Upstream project |
| --- | --- | --- |
| Runtime | Classic worker, Pyodide 0.24.0 | [Module worker](https://github.com/simonw/datasette-lite/blob/0373dce726a4d9a7654108288ecc3f5cb1e31497/webworker.js), Pyodide 314.0.8 with Python 3.14 |
| Packages | Always installs h11 0.12.0 and httpx 0.23 before Datasette | Includes prereleases by default, supports stable or exact versions via `?ref=`, uses the old HTTP pins as a fallback |
| Navigation | Hash links and GET requests via `ds.client`, inline CSS and custom table script | [Shell and iframe](https://github.com/simonw/datasette-lite/blob/0373dce726a4d9a7654108288ecc3f5cb1e31497/shell.js) with a [service worker](https://github.com/simonw/datasette-lite/blob/0373dce726a4d9a7654108288ecc3f5cb1e31497/sw.js) forwarding requests to ASGI, including POST, assets and streaming downloads |
| Data | One SQLite URL, CSV, JSON, SQL, Parquet, metadata and local datapackage conversion | [Additional options](https://github.com/simonw/datasette-lite/blob/0373dce726a4d9a7654108288ecc3f5cb1e31497/README.md) include multiple databases, configuration, foreign keys and plugin management |

The [npm component](https://www.npmjs.com/package/datasette-lite/v/0.1.0-alpha.3)
bundles dependencies but its public API lacks template directory and remote
metadata options. The builder uses the upstream site's shell and workers
instead. No Node installation is needed. These builds still fetch Pyodide
and packages at runtime.

## Published links

Check old links before switching traffic. The builder rejects `install`, `sql`,
`root`, `config`, `s.*`, `sqlite`, `repo` and `ref` in the outer query string.
Move remote imports to [published files](README.md#published-data). Convert
SQL setup scripts to a SQLite file before publication. SQL queries within
Datasette routes after the hash still work. The default theme retains the
built-in example databases when no data is selected.

Imported metadata and `custom.datasette` can supply titles, descriptions,
HTTP or HTTPS attribution links, label columns, column descriptions and
table ordering. Put scripts and styles in the trusted theme. Descriptions
render as text. For `description_html`, only literal lowercase formatting tags
without attributes survive as markup (`strong`, `em`, `b`, `i`, `code`, `p`,
`ul`, `ol`, `li` and `br`). Other markup renders as text.

## Updating Datasette

The version is pinned in `DATASETTE_VERSION` in
`src/datasette_lite_builder/build.py`. The upstream `?ref=` option is rejected.
For a future upgrade, change the pin and run the browser suite before
publishing. For Datasette 1.x, revisit the SQL form route, table metadata,
stylesheet URLs, label column configuration and mySociety templates.

### Custom themes

Keep the loading template in `templates/lite_index.html` and extend
`base_lite_index.html`. The new loading screen uses an ordered list for
progress. The `loading_banner`, `loading_spinner` and `loading_note` blocks
control the header, spinner and explanatory text. See the mySociety theme
for an example that reuses `loading_spinner.html`. Preserve the heading in
`above_loading` and the `processedParams` hooks. A full replacement host page needs to supply the shell DOM and
module script itself. Keep Datasette templates in `templates/`. Use Datasette URL helpers
inside templates so links include the session prefix. Local theme CSS files
are published at their relative paths. Resolve image URLs relative to the
stylesheet. Use `static/` for images.

### Relationships

For CSV, JSON and Parquet imports into the single `data` database, resource
names must match imported table names. A package named `data` also works
when other SQLite databases are present. The adapter supports a string or
list for `schema.primaryKey` and single-column `schema.foreignKeys`, including
self-references. Composite foreign keys and references to missing resources
are skipped. Explicit `?pk=` or `?fk=` parameters replace the corresponding
set of inferred keys. Existing SQLite files retain their own schema.

### Release checks

Run the browser suite against Chromium. It covers the default SQL flow,
deployment at a nested path, theme loading, metadata ordering, native
table scripts, navigation, SQL forms, CSV responses and links between imported
CSV and JSON tables. Before switching production, test your real datasets,
custom templates, Parquet imports and a returning browser.

CI audits the Poetry lock and the Python distributions installed in the
Chromium worker, including optional Parquet dependencies, on test runs and
weekly. To capture that browser list locally, run
`BROWSER_REQUIREMENTS=/tmp/browser.txt poetry run pytest -m browser`.
The browser audit excludes only [PYSEC-2026-113](https://osv.dev/vulnerability/PYSEC-2026-113).
It concerns Arrow IPC pre-buffering unavailable through the Python bindings.
Remove the exception once Pyodide ships PyArrow 23.0.1 or newer.

Deploy the entire tested directory over HTTPS. Keep the old deployment
outside the new service worker scope and switch links back to it to roll
back. Do not share a scope with another application's service worker.

## Updating the vendored files

`upstream/version.txt` pins the full Git commit of
[Datasette Lite](https://github.com/simonw/datasette-lite). The pristine
files are in `upstream/original/` under the upstream Apache 2.0 license.
The script applies `upstream/patches/` and writes the resulting files to
`src/datasette_lite_builder/jinja_templates/upstream/`. It renames
`index.html` to `base_lite_index.html` for the Jinja loader. The package
includes these generated files so normal builds need no checkout or Git.

| Patch | Builder changes |
| --- | --- |
| `index.patch` | Jinja theme blocks, startup parameters and version attribute |
| `shell.patch` | Pinned Datasette release, theme settings, analytics and optional loading buttons |
| `webworker.patch` | Template installation, local stylesheets, datapackage conversion and relationships |

The service worker and license currently pass through unchanged.

### Upgrade to another commit

Run these commands from a checkout with Python 3.11+ and Git. Set
`UPSTREAM_SHA` to the full 40-character commit SHA from the upstream repository.

```sh
script/update-upstream --check
script/update-upstream --commit "$UPSTREAM_SHA"
script/update-upstream --check
poetry run pytest
```

With no arguments, `script/update-upstream` downloads the pinned revision
again. Downloads and patch application happen in a temporary directory.
If Git reports a conflict, the script leaves the pin, snapshot and packaged
files unchanged. Compare the failing patch with the target revision, adjust
its context and retry the same command. Review the diff, including changes
to the service worker protocol and license. Commit the snapshot, version,
patches and packaged files together.

### Change the local customisations

Edit the packaged files, then run `script/update-upstream --refresh-patches`
to regenerate the patch set from the differences against the snapshot.
Alternatively, edit a patch and run `script/update-upstream --apply` to
rebuild the packaged files. Applying or downloading overwrites unrecorded
edits to those files. Both local commands work offline.

`script/update-upstream --check` compares the packaged files byte for byte
with a fresh offline patch application. The test suite runs this check in CI.
