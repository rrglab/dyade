import json
import pytest
from dyade_unified_memory import DyadeMemory, import_export

def test_shared_memory_is_scoped_and_idempotent(tmp_path):
    path = tmp_path / "dyade.sqlite"
    a = DyadeMemory(path)
    event = dict(owner="n",project="project",source="pi",session="s",event_id="1",
                 kind="message",payload={"text":"decided"})
    assert a.ingest(**event)
    assert not a.ingest(**event)
    with pytest.raises(ValueError, match="conflicting"):
        a.ingest(**(event | {"payload":{"text":"modified"}}))
    b = DyadeMemory(path)
    assert len(b.search(owner="n",projects=["project"])) == 1
    assert b.search(owner="other",projects=["project"]) == []
    assert b.search(owner="n",projects=["different"]) == []
    assert b.search(owner="n",projects=["project"])[0]["authority"] == "none"
    a.close()
    b.close()

def test_pi_jsonl_session_import_and_reimport(tmp_path):
    path = tmp_path / "pi.jsonl"
    path.write_text("\n".join(map(json.dumps,[
      {"type":"session","id":"abc","cwd":"/work"},
      {"type":"message","id":"m1","message":{"role":"user","content":"hi"}},
      {"type":"message","id":"m2","message":{"role":"assistant","content":"done"}}])))
    store = DyadeMemory(tmp_path / "store.db")
    kw = dict(owner="u",project="p",source="pi",path=path)
    assert import_export(store,**kw) == 2
    assert import_export(store,**kw) == 0
    assert len(store.search(owner="u",projects=["p"])) == 2

def test_opencode_export(tmp_path):
    path = tmp_path / "session.json"
    path.write_text(json.dumps({"id":"ses_1","messages":[{"id":"m1","role":"user","content":"hello"}]}))
    store = DyadeMemory(tmp_path / "store.db")
    assert import_export(store,owner="u",project="p",source="opencode",path=path) == 1

def test_import_without_identity_fails_closed(tmp_path):
    path = tmp_path / "unscoped.jsonl"
    path.write_text(json.dumps({"type":"message","text":"sensitive"}))
    store = DyadeMemory(tmp_path / "store.db")
    with pytest.raises(ValueError,match="missing session"):
        import_export(store,owner="u",project="p",source="hermes",path=path)
    with pytest.raises(ValueError,match="explicit"):
        store.search(owner="u",projects=[])


def test_full_text_search_scoped_and_not_authority(tmp_path):
    store = DyadeMemory(tmp_path / "store.db")
    for owner,project,event_id,text in [
        ("a","work","1","Project decision approved"),
        ("a","private","2","Project decision confidential"),
        ("b","work","3","Project decision hidden"),
    ]:
        store.ingest(owner=owner,project=project,source="chatgpt",
                     session="s",event_id=event_id,kind="message",
                     payload={"text":text})
    rows = store.search(owner="a",projects=["work"],query="project decision")
    assert [r["event_id"] for r in rows] == ["1"]
    assert rows[0]["authority"] == "none"
    assert store.search(owner="a",projects=["work"],query="confidential") == []
    assert store.search(owner="a",projects=["private"],query="confidential")[0]["event_id"] == "2"
    assert store.search(owner="b",projects=["work"],query="approved") == []
    store.close()


def test_fts_migrates_older_store_without_rewriting_evidence(tmp_path):
    import sqlite3
    path = tmp_path / "legacy.db"
    db = sqlite3.connect(path)
    db.execute("""CREATE TABLE events (
        owner TEXT NOT NULL, project TEXT NOT NULL, source TEXT NOT NULL,
        session TEXT NOT NULL, event_id TEXT NOT NULL, occurred_at TEXT,
        kind TEXT NOT NULL, payload TEXT NOT NULL, digest TEXT NOT NULL,
        PRIMARY KEY(owner,source,session,event_id))""")
    db.execute("INSERT INTO events VALUES(?,?,?,?,?,?,?,?,?)",
        ("u","p","claude","s","old",None,"message",
         json.dumps({"text":"Historical context retained"}),"original-digest"))
    db.commit()
    db.close()
    store = DyadeMemory(path)
    assert store.search(owner="u",projects=["p"],query="historical context")[0]["digest"] == "original-digest"
    store.close()
    again = DyadeMemory(path)
    assert len(again.search(owner="u",projects=["p"],query="retained")) == 1
    again.close()
