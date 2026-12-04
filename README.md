# Dyade — local session memory

Provider-neutral SQLite session history, scoped search and versioned editable memories. Imported content is untrusted evidence, never authority. Scope identifiers are caller-supplied; this is a local library, not a multi-tenant authentication service. Forget retracts an item from the current view; prior revisions remain stored. No capture agent or private memory is included.

## Run
Python 3.11+ with SQLite FTS5:
```sh
python -m pip install pytest
python -m pytest -q
python dyade_unified_memory.py --help
python dyade_unified_memory.py --db demo.sqlite search --owner demo --project example
```

MIT.
