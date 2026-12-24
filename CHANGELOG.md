# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

[comment]: # (Template for updates)
## [Unreleased]
### Added
- Import datapackage primary and foreign keys for matching tables.

### Security
- Restrict published data sources and metadata, and disable runtime changes from links.
- Update browser packages and audit the builder and browser environments in CI.
- Bind previews to loopback and limit published theme files.

### Changed
- Use the upstream shell for all builds. It requires HTTPS or localhost and service workers.
- Align the mySociety theme with the data catalogue and use the available width for tables on desktop and mobile.
- Restore the centred mySociety loading screen and spinner.
- Require Python 3.11 or later for the builder and use 3.11 in the composite Action.
- Support preview server startup with spawn and forkserver on newer Python versions.
- Pin upstream Datasette to 0.65.7. See the [upgrade guide](UPGRADE.md).

## [0.1.0] - 2023-09-07
### Added
- Initial release.

## [x.x.x] - YYYY-MM-DD
### Added
- Anything added since last version
### Changed
- Anything changed from last version