"""Explicit, revisable Dyade memories. No authority is derived from memory."""
import hashlib
import json
import sqlite3
from datetime import datetime, timezone

class EditableMemory:
    def __init__(self, db):
        self.db = sqlite3.connect(db, timeout=5)
        self.db.execute("""CREATE TABLE IF NOT EXISTS editable_memory_revisions (
            owner TEXT NOT NULL, project TEXT NOT NULL, memory_id TEXT NOT NULL,
            revision INTEGER NOT NULL, content TEXT, source TEXT NOT NULL,
            source_ref TEXT NOT NULL, recorded_at TEXT NOT NULL,
            revoked INTEGER NOT NULL CHECK(revoked IN (0,1)),
            digest TEXT NOT NULL,
            PRIMARY KEY(owner,project,memory_id,revision)
        )""")
        self.db.execute("CREATE INDEX IF NOT EXISTS editable_memory_scope ON editable_memory_revisions(owner,project,memory_id,revision)")

    @staticmethod
    def _identity(*values):
        if any(not isinstance(v,str) or not v.strip() or len(v)>256 for v in values):
            raise ValueError("explicit bounded identity required")

    def put(self, *, owner, project, memory_id, content, source, source_ref, expected_revision=0):
        self._identity(owner,project,memory_id,source,source_ref)
        if not isinstance(content,str) or not content.strip() or len(content)>65536:
            raise ValueError("bounded memory content required")
        return self._change(owner,project,memory_id,content,source,source_ref,expected_revision,False)

    def forget(self, *, owner, project, memory_id, source, source_ref, expected_revision):
        self._identity(owner,project,memory_id,source,source_ref)
        return self._change(owner,project,memory_id,None,source,source_ref,expected_revision,True)

    def _change(self,owner,project,memory_id,content,source,source_ref,expected_revision,revoked):
        if type(expected_revision) is not int or expected_revision<0:
            raise ValueError("explicit nonnegative expected revision required")
        self.db.execute("BEGIN IMMEDIATE")
        try:
            row=self.db.execute("""SELECT revision,revoked FROM editable_memory_revisions
                WHERE owner=? AND project=? AND memory_id=?
                ORDER BY revision DESC LIMIT 1""",(owner,project,memory_id)).fetchone()
            current=row[0] if row else 0
            if current!=expected_revision:
                raise ValueError("stale memory revision")
            if revoked and (not row or row[1]):
                raise ValueError("memory is absent or already revoked")
            revision=current+1
            encoded=json.dumps([owner,project,memory_id,revision,content,source,source_ref,bool(revoked)],
                               ensure_ascii=False,separators=(",",":"))
            digest=hashlib.sha256(encoded.encode()).hexdigest()
            self.db.execute("""INSERT INTO editable_memory_revisions VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (owner,project,memory_id,revision,content,source,source_ref,
                 datetime.now(timezone.utc).isoformat(),int(revoked),digest))
            self.db.commit()
            return dict(memory_id=memory_id,revision=revision,revoked=revoked,digest=digest,authority="none")
        except Exception:
            self.db.rollback()
            raise

    def current(self, *, owner, projects, limit=100):
        self._identity(owner)
        if not isinstance(projects,(list,tuple)) or not projects:
            raise ValueError("explicit projects required")
        for project in projects:
            self._identity(project)
        if type(limit) is not int or not 1<=limit<=100:
            raise ValueError("limit must be 1..100")
        marks=",".join("?" for _ in projects)
        rows=self.db.execute(f"""SELECT r.project,r.memory_id,r.revision,r.content,r.source,r.source_ref,
            r.recorded_at,r.digest FROM editable_memory_revisions r
            WHERE r.owner=? AND r.project IN ({marks}) AND r.revoked=0
            AND r.revision=(SELECT MAX(n.revision) FROM editable_memory_revisions n
                WHERE n.owner=r.owner AND n.project=r.project AND n.memory_id=r.memory_id)
            ORDER BY r.recorded_at DESC,r.memory_id LIMIT ?""",[owner,*projects,limit]).fetchall()
        return [dict(project=r[0],memory_id=r[1],revision=r[2],content=r[3],source=r[4],
            source_ref=r[5],recorded_at=r[6],digest=r[7],verification="unverified",
            authority="none") for r in rows]

    def close(self):
        self.db.close()
