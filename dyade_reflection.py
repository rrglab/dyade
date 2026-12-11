"""Scoped, replayable reflection candidates. No inference or authority by default."""
from dataclasses import dataclass
import hashlib
import json

def _hash(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode()).hexdigest()

@dataclass(frozen=True)
class Evidence:
    id: str
    source: str
    session: str
    event_id: str
    occurred_at: str | None
    kind: str
    payload_json: str
    digest: str

@dataclass(frozen=True)
class Snapshot:
    owner: str
    project: str
    query: str
    limit: int
    evidence: tuple[Evidence, ...]
    digest: str

@dataclass(frozen=True)
class Reflection:
    insight: str
    source_ids: tuple[str, ...]
    snapshot_digest: str
    receipt: str
    authority: str = "none"


def snapshot(store, *, owner, project, query="", limit=20):
    """Read a bounded view of one explicit scope; not the global database head."""
    if not all(isinstance(x, str) and x.strip() for x in (owner, project)):
        raise ValueError("explicit single owner and project required")
    rows = store.search(owner=owner, projects=[project], query=query, limit=limit)
    evidence = tuple(Evidence(
        _hash([owner, project, r["source"], r["session"], r["event_id"]]),
        r["source"], r["session"], r["event_id"], r["occurred_at"], r["kind"],
        json.dumps(r["payload"], ensure_ascii=False, sort_keys=True, separators=(",", ":")),
        r["digest"]) for r in rows)
    return Snapshot(owner, project, query, limit, evidence,
                    _hash([owner, project, query, limit, [vars(e) for e in evidence]]))


def model_view(snap):
    """Only the selected observations; host retains scope and receipt metadata."""
    return tuple((e.id, e.payload_json) for e in snap.evidence)


def admit(store, snap, *, insight, source_ids, reviewer):
    """Require current readback, distinct cited payloads and separate text review.

    The injected reviewer is responsible for semantic grounding and independence.
    An admitted reflection is still a candidate, not a fact or execution grant.
    """
    if not isinstance(insight, str) or not insight.strip():
        return None
    if not isinstance(source_ids, (tuple, list)) or any(
            not isinstance(i, str) for i in source_ids):
        return None
    ids = tuple(sorted(set(source_ids)))
    by_id = {e.id: e for e in snap.evidence}
    if len(ids) < 2 or any(i not in by_id for i in ids):
        return None
    cited = tuple(by_id[i] for i in ids)
    if len({e.payload_json for e in cited}) < 2:
        return None
    def current():
        return snapshot(store, owner=snap.owner, project=snap.project,
                        query=snap.query, limit=snap.limit) == snap
    if not current():
        return None
    try:
        if reviewer(insight, cited) is not True:
            return None
    except Exception:
        return None
    if not current():
        return None
    return Reflection(insight, ids, snap.digest, _hash([snap.digest, insight, ids]))
