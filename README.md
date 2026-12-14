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

[RSAL 1.0](LICENSE), source-available.

## Scoped reflection candidates

`dyade_reflection.snapshot` reads a bounded, single-project evidence view from
the existing DyadeMemory store. `model_view` returns source IDs and observation
payloads; the host retains scope and a content-addressed snapshot. `admit`
requires at least two distinct cited payloads, an explicit semantic reviewer
returning true, and unchanged scoped readback before and after review. A
reflection is only a candidate with no authority; callers must protect private
data and establish reviewer independence. The receipt is a deterministic
digest, not a signature, and the snapshot covers the selected view rather
than the entire database. Identical content is not counted twice.

Independent implementation inspired by Muse grounded reflection
(https://github.com/wlsdks/muse-agent, MIT) and AttuneGraph's separate
model view and evidence proof (https://github.com/wlsdks/attunegraph,
Apache-2.0). Neither upstream engine is a dependency.

## Licensing
Prospective releases follow [RSAL 1.0](LICENSE): free internal commercial use for up to two human users; commercial licensing from the third. AI agents do not count as people. Prior MIT grants remain valid; see [historical notice](LICENSE-LEGACY-MIT.txt). Paid subscriptions follow the [commercial policy](https://github.com/rrglab/rrglab/blob/main/COMMERCIAL-SUBSCRIPTION-POLICY.txt).
