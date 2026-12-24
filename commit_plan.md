# Commit plan

The upgrade is committed locally on `datasette-upgrade`. The checklists track implementation and verification.

## Commit sequence

- `32cdd68` Require Python 3.11 and run local previews on loopback across process start methods
- `ea4535c` Vendor the pristine Datasette Lite snapshot at 0373dce7
- `977302e` Convert datapackage relationships and restrict imported metadata to safe display fields
- `2fbb0c2` Define shared startup and data URL restrictions for published sites
- `7201490` Replace the classic renderer with the upstream shell and workers
- `10ae62b` Restore the mySociety loading screen, full-width tables and stacked filters
- `1cf0bd6` Track local Datasette Lite patches and verify reproducible updates offline
- `7bb0e82` Test publishing restrictions, metadata, browser navigation and theme layout
- `48bb25f` Pin GitHub Actions, limit permissions and audit Poetry and browser dependencies
- Document the migration, release checks and commit sequence in this final documentation commit.

## Existing upgrade

- [x] Raise the builder minimum to Python 3.11, update Poetry and CI, and fix preview startup.
- [x] Adopt the upstream iframe and service worker, retain a single stable Datasette pin, and remove the classic renderer.
- [x] Restore the mySociety theme, full-width tables, stacked filters and datapackage relationships.
- [x] Track the upstream revision, pristine files and patches with an offline consistency check.

## Publishing security

- [x] Restrict startup and additional data sources, validate mySociety links and retain the interactive SQL editor. Test permitted and rejected inputs in Chromium.
- [x] Treat incoming metadata as untrusted. Test text, HTML, links and asset handling for regular metadata and datapackages.
- [x] Update browser dependencies, remove obsolete fallbacks and check the actual browser package versions.
- [x] Limit theme packaging and preview exposure. Test hidden files, credentials, symlinks and loopback serving.
- [x] Pin Actions, minimise workflow permissions, configure Dependabot and scan builder and browser packages.
- [x] Refresh patches and documentation, run the full suite and check the wheel.

Deployment domain and security header changes are outside this plan.

## Local verification

- Python 3.11 passed all 19 tests, including seven Chromium tests. Python 3.14 passed the 12 offline tests.
- A local mySociety build loaded the published UK local authorities example. Checked navigation and table sizing at 390 and 1440 pixels.
- Audited 37 Poetry lock entries and 37 browser packages with pip-audit 2.10.1. The browser audit excludes [PYSEC-2026-113](https://osv.dev/vulnerability/PYSEC-2026-113) because the affected API is unavailable from Python. Remove this exception when Pyodide provides PyArrow 23.0.1 or newer.
- Verified the upstream patches, wheel contents, workflow YAML, Ruff and Git whitespace checks.

## After pushing

- [ ] Confirm the GitHub Actions matrix on Python 3.11 through 3.14 and the browser audit on 3.11.
- [ ] Check the release workflow on main when merging. Only the job updating tags and the Action README should have write access.
