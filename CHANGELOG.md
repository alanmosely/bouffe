# Changelog

## 0.1.0 · 2026-12-12

First stable source release for private household installations.

- Independent edits for dinners, family preferences and ratings, with conflict checks for weekly groceries.
- Optional external desktop library, staged and release privacy checks, pinned dependencies and weekly update checks.
- Manual recipes, URL queues and model-assisted imports with review, attribution and revision history.
- Mobile cooking view, live serving adjustment, search, family ratings, weekly planning and shared groceries.
- Separate assistant permissions for recipe queries, draft imports, planning previews and plan edits.
- Nightly backups with automatic restore checks and retention, plus Linux user service and timer examples.
- Docker installation with trial restore, readiness checks and verified private backups.
- Modular server and client, synthetic examples and source packaging with an explicit file list.

### Compatibility

The refactor retains the existing HTTP routes, SQLite tables and v1 ZIP format. Existing installations should follow the [upgrade instructions](README.md#upgrades-and-recovery). Keep a full backup and an independent copy of the prior release.
