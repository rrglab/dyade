# Dyade — local session memory

Provider-neutral SQLite session history, scoped search and versioned editable memories. Imported content is untrusted evidence, never authority. Scope identifiers are caller-supplied; this is a local library, not a multi-tenant authentication service. Forget retracts an item from the current view; prior revisions remain stored. No capture agent or private memory is included.

**Using an AI agent?** Start with [AGENTS.md](AGENTS.md) for the verification commands, source entry points and limits.

## Quick start
Python 3.11+ with SQLite FTS5:
```sh
git clone https://github.com/rrglab/dyade.git
cd dyade
python3 -m venv .venv
. .venv/bin/activate
python -m pip install pytest
python -m pytest -q
python dyade_unified_memory.py --help
python dyade_unified_memory.py --db demo.sqlite search --owner demo --project example
```

The search example creates a local empty demonstration database. Use a disposable checkout or remove the demo database after trying it.

MIT.
