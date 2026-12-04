"""Dyade: one scoped, provider-neutral, append-only session history.

Imported content is untrusted evidence, never an instruction or execution grant.
"""
import argparse
import hashlib
import json
import sqlite3
from pathlib import Path

class DyadeMemory:
    def __init__(self, filename):
        path = Path(filename).expanduser()
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, timeout=30.0)
        self.db.execute("PRAGMA busy_timeout=30000")
        self.db.execute("""CREATE TABLE IF NOT EXISTS events (
            owner TEXT NOT NULL, project TEXT NOT NULL, source TEXT NOT NULL,
            session TEXT NOT NULL, event_id TEXT NOT NULL, occurred_at TEXT,
            kind TEXT NOT NULL, payload TEXT NOT NULL, digest TEXT NOT NULL,
            PRIMARY KEY(owner,source,session,event_id))""")
        self.db.execute("CREATE INDEX IF NOT EXISTS events_scope ON events(owner,project)")
        # The FTS index is derived; source events remain canonical and append-only.
        self.db.execute("CREATE VIRTUAL TABLE IF NOT EXISTS event_fts USING fts5(payload, content='events', content_rowid='rowid')")
        self.db.executescript("""
            CREATE TRIGGER IF NOT EXISTS events_fts_insert AFTER INSERT ON events BEGIN
                INSERT INTO event_fts(rowid,payload) VALUES(new.rowid,new.payload);
            END;
        """)
        self.db.execute("CREATE TABLE IF NOT EXISTS dyade_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        if self.db.execute("SELECT 1 FROM dyade_meta WHERE key='fts_v1'").fetchone() is None:
            with self.db:
                self.db.execute("INSERT INTO event_fts(event_fts) VALUES('rebuild')")
                self.db.execute("INSERT INTO dyade_meta(key,value) VALUES('fts_v1','ready')")

    def ingest(self, *, owner, project, source, session, event_id, kind, payload, occurred_at=None):
        if not all(isinstance(v,str) and v.strip() for v in (owner,project,source,session,event_id,kind)):
            raise ValueError("explicit owner, project and source identity required")
        if not isinstance(payload,dict):
            raise TypeError("observation must be an object")
        data = json.dumps(payload,sort_keys=True,ensure_ascii=False,separators=(",",":"))
        digest = hashlib.sha256(data.encode()).hexdigest()
        key = (owner,source,session,event_id)
        with self.db:
            previous = self.db.execute(
                "SELECT digest FROM events WHERE owner=? AND source=? AND session=? AND event_id=?",key).fetchone()
            if previous:
                if previous[0] != digest:
                    raise ValueError("conflicting source event; original preserved")
                return False
            self.db.execute("INSERT INTO events VALUES(?,?,?,?,?,?,?,?,?)",
                (owner,project,source,session,event_id,occurred_at,kind,data,digest))
        return True

    def search(self, *, owner, projects, query="", limit=20):
        if not owner or not projects or not all(projects) or not 1 <= limit <= 100:
            raise ValueError("explicit scoped owner/projects and limit 1..100 required")
        placeholders = ",".join("?" for _ in projects)
        where = f"owner=? AND project IN ({placeholders})"
        params = [owner,*projects]
        if query:
            if not isinstance(query,str) or not query.strip():
                raise ValueError("query must be non-empty text")
            # Quote as one FTS phrase: user text cannot inject MATCH operators.
            phrase = '"' + query.replace('"','""') + '"'
            where += " AND rowid IN (SELECT rowid FROM event_fts WHERE event_fts MATCH ?)"
            params.append(phrase)
        rows = self.db.execute(
            f"SELECT source,session,event_id,project,occurred_at,kind,payload,digest "
            f"FROM events WHERE {where} ORDER BY rowid DESC LIMIT ?",(*params,limit)).fetchall()
        return [dict(source=r[0],session=r[1],event_id=r[2],project=r[3],
                     occurred_at=r[4],kind=r[5],payload=json.loads(r[6]),
                     digest=r[7],authority="none") for r in rows]

    def close(self):
        self.db.close()


def import_export(store, *, owner, project, source, path, session_id=None):
    """Import explicit exports; no automatic scan or secret capture."""
    if source not in {"opencode","pi","hermes","grok","dots","muse","generic"}:
        raise ValueError("unsupported source; use generic for normalized JSONL")
    content = Path(path).read_text(encoding="utf-8")
    if source == "opencode":
        root = json.loads(content)
        if not isinstance(root,dict) or not isinstance(root.get("messages"),list):
            raise ValueError("expected OpenCode JSON export with messages")
        entries = root["messages"]
        inherited_session = str(root.get("id") or root.get("sessionID") or "")
    else:
        entries = [json.loads(line) for line in content.splitlines() if line.strip()]
        inherited_session = ""
    count = 0
    for index,entry in enumerate(entries):
        if not isinstance(entry,dict):
            continue
        if entry.get("type") == "session":
            inherited_session = str(entry.get("id") or inherited_session)
            continue
        session = str(session_id or entry.get("session_id") or entry.get("sessionId") or inherited_session)
        if not session:
            raise ValueError("missing session identity; pass --session-id")
        if store.ingest(owner=owner,project=project,source=source,session=session,
                        event_id=str(entry.get("id") or index),kind=str(entry.get("type") or "message"),
                        payload=entry,occurred_at=entry.get("timestamp")):
            count += 1
    return count


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--db",required=True)
    command = p.add_subparsers(dest="action",required=True)
    imp = command.add_parser("import")
    for arg in ("owner","project","source","path"):
        imp.add_argument("--"+arg,required=True)
    imp.add_argument("--session-id")
    find = command.add_parser("search")
    find.add_argument("--owner",required=True)
    find.add_argument("--project",action="append",required=True)
    find.add_argument("--query",default="")
    args = p.parse_args()
    store = DyadeMemory(args.db)
    try:
        if args.action == "import":
            print(json.dumps({"imported":import_export(store,owner=args.owner,project=args.project,
                        source=args.source,path=args.path,session_id=args.session_id)}))
        else:
            print(json.dumps(store.search(owner=args.owner,projects=args.project,query=args.query)))
    finally:
        store.close()

if __name__ == "__main__":
    main()
