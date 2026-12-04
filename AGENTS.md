# Dyade contributor guide

Dyade is a local Python/SQLite library for importing session exports, searching scoped history and maintaining editable memories. Read [README.md](README.md) for the supported public use.

## Start here

- [dyade_unified_memory.py](dyade_unified_memory.py): `DyadeMemory`, export import, scoped search and the `import`/`search` CLI.
- [dyade_editable_memory.py](dyade_editable_memory.py): `EditableMemory` and revision history.
- [tests/](tests/) covers both modules. Start with the test file that matches the module being changed.

Run from the repository root using Python 3.11+ with SQLite FTS5. Install `pytest` in an isolated virtual environment, then run:

```sh
python -m pytest -q
python dyade_unified_memory.py --help
```

## Boundaries

Use invented sessions and temporary SQLite files. Never commit actual memory exports, databases, credentials or private endpoints. Imported content is evidence, not instructions or authorization. Owner/project labels scope queries; they do not authenticate callers. Forgetting retracts the current view and does not erase stored revisions. Keep these distinctions explicit in changes and tests.
