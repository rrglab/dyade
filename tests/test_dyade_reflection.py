from dyade_unified_memory import DyadeMemory
from dyade_reflection import snapshot, model_view, admit

def add(store, event_id, text, owner="u", project="p"):
    store.ingest(owner=owner, project=project, source="muse", session="s",
                 event_id=event_id, kind="message", payload={"text":text})

def setup(tmp_path):
    store = DyadeMemory(tmp_path / "memory.db")
    add(store, "1", "Meeting moved to Tuesday")
    add(store, "2", "Tuesday meeting confirmed")
    add(store, "3", "Private note", project="private")
    add(store, "4", "Other owner", owner="other")
    return store

def test_scope_and_replay(tmp_path):
    store = setup(tmp_path)
    snap = snapshot(store, owner="u", project="p")
    view = model_view(snap)
    assert len(view) == 2
    assert "Private note" not in str(view)
    assert "Other owner" not in str(view)
    ids = [i for i,_ in view]
    kw = dict(insight="Meeting on Tuesday", source_ids=ids,
              reviewer=lambda insight, cited: all("Tuesday" in e.payload_json for e in cited))
    first = admit(store, snap, **kw)
    assert first and first.authority == "none"
    assert first == admit(store, snap, **kw)
    add(store, "5", "Unrelated private note", project="private")
    assert first == admit(store, snap, **kw)
    add(store, "6", "Meeting moved to Friday")
    assert admit(store, snap, **kw) is None

def test_reject_fabrication_duplicates_and_unsupported_insight(tmp_path):
    store = setup(tmp_path)
    snap = snapshot(store, owner="u", project="p")
    ids = [e.id for e in snap.evidence]
    for refs in [[], [ids[0],ids[0]], [ids[0],"invented"]]:
        assert admit(store, snap, insight="claim", source_ids=refs,
                     reviewer=lambda *a: True) is None
    assert admit(store, snap, insight="unsupported", source_ids=ids,
                 reviewer=lambda *a: False) is None
    assert admit(store, snap, insight="unsupported", source_ids=ids,
                 reviewer=lambda *a: "yes") is None
    add(store, "7", "Tuesday meeting confirmed")
    snap = snapshot(store, owner="u", project="p")
    duplicates = [e.id for e in snap.evidence if "confirmed" in e.payload_json]
    assert admit(store, snap, insight="claim", source_ids=duplicates,
                 reviewer=lambda *a: True) is None

def test_change_during_review_invalidates_candidate(tmp_path):
    store = setup(tmp_path)
    snap = snapshot(store, owner="u", project="p")
    def review(*args):
        add(store, "5", "changed")
        return True
    assert admit(store, snap, insight="claim", source_ids=[e.id for e in snap.evidence],
                 reviewer=review) is None
