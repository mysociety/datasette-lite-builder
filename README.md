# Datasette Lite Builder

[Datasette-lite](https://github.com/simonw/datasette-lite) is a pyodide wrapper for Datasette that runs it locally in the browser through Javascript.

This is a builder to construct custom versions of Datasette lite. Primarily for a mySociety themed version but it can be used more generally.

## Requirements

The builder requires Python 3.11 or later. From a checkout, run `poetry install`
and use `poetry run python -m datasette_lite_builder --help`.

The generated site runs its own Python in the browser. See the
[upgrade guide](UPGRADE.md) for migration steps, the upstream Datasette Lite
review and deployment checks. Maintainers can use the [upstream update script](UPGRADE.md#updating-the-vendored-files) to refresh the browser files and reapply local patches.

## Usage

Run a local preview at http://localhost:4000/ with the new browser runtime.

```sh
poetry run python -m datasette_lite_builder serve --theme mysoc
```

Build the same site for static hosting.

```sh
poetry run python -m datasette_lite_builder build --theme mysoc --output-dir _site
```

Both commands accept `--theme default` or `--theme mysoc`. Pass `--config-dir PATH`
to supply your own theme instead. Use `--serve-dir` to change the preview
directory. The preview server rebuilds the site when theme files change.

The builder uses Datasette 0.65.7 with the Datasette Lite service worker.
Publish the **entire output directory**. The site needs HTTPS or
localhost, browser service worker support and network access for Pyodide
and Python packages. Use a dedicated path for each deployment.

## Themes

Use a trusted theme directory. The builder embeds files ending in `.html`,
`.jinja` or `.jinja2` from `templates/` and CSS files outside `static/`.
See the [Datasette template guide](https://docs.datasette.io/en/stable/custom_templates.html).
Use `templates/lite_index.html` to customise the loading screen.

The builder copies web assets such as images, fonts, stylesheets and scripts
from `static/`. It skips hidden files, hidden directories and symbolic links.
Keep secrets outside the theme. Build into a fresh directory outside the theme
because the builder preserves existing output files.

### GitHub Action

This repo can also be used as a step in a Github Action. This is meant for injecting a datasette instance as part of a static site that is primarily rendered from a separate framework. 

The build step only needs `contents: read`. See the [separate readme](ACTION_README.md) for more details.

## Published data

Place public data and metadata under the generated site's directory, outside
`app/`. File URLs must use HTTP or HTTPS and match the selected format. Use
letters, digits, dots, underscores and hyphens in filenames. Credentials,
query strings, fragments and redirects are unsupported. Both themes also
accept files at `https://pages.mysociety.org/REPO/data/PACKAGE/VERSION/FILE`.
The mySociety theme accepts `?mysoc=REPO/PACKAGE/VERSION`.

Visitors can run interactive SQL queries. Links cannot install plugins,
load SQL scripts, change the runtime or supply configuration. See the
[upgrade guide](UPGRADE.md#published-links) for affected parameters.

## Data packages

Use `?url=places.sqlite&metadata=datapackage.json#/places` to load a database
with [Frictionless](https://specs.frictionlessdata.io/data-package/) metadata.
The package name should match the database name. Both database and table
metadata accept display overrides in `custom.datasette`. The mySociety theme orders
tables by `custom.dataset_order`.

To import CSV and JSON together, try
`?csv=towns.csv&json=areas.json&metadata=datapackage.json#/data/towns`.
If resource names match the imported table names, the builder can turn
schema keys into browsable links. See the [upgrade guide](UPGRADE.md) for
the supported keys and overrides.
