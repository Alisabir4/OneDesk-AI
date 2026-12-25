"""Demo workspace persistence. Uploaded file contents are never stored here."""
import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from .config import setting

def initial_state():
    return {"preferences": {"country": "Pakistan", "region": "", "city": "", "language": "English"},
            "saved": [], "recent": [], "applications": [], "reminders": [], "documents": [], "chat": [], "checklists": {}}


class WorkspaceState(dict):
    """Workspace data and the stored version it was read from."""

    def __init__(self, data, snapshot):
        super().__init__(data)
        self.snapshot = snapshot


class WorkspaceConflict(Exception):
    """The stored workspace changed since this copy was loaded."""


class WorkspaceWriteError(Exception):
    """The workspace could not be saved."""

class Workspace:
    def __init__(self, path=None, database_url=None):
        self.url = database_url if database_url is not None else setting("DATABASE_URL")
        self.path = Path(path or setting("ONEDESK_DATA_PATH", ".onedesk/workspace.sqlite3"))
        if not self.url:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as db:
            db.execute("CREATE TABLE IF NOT EXISTS onedesk_streamlit_workspace (id TEXT PRIMARY KEY, data TEXT NOT NULL)")

    @contextmanager
    def connection(self):
        if self.url:
            import psycopg
            with psycopg.connect(self.url, connect_timeout=10) as db:
                yield db
        else:
            db = sqlite3.connect(self.path)
            try:
                with db:
                    yield db
            finally:
                db.close()

    def execute(self, db, sql, values=()):
        return db.execute(sql.replace("?", "%s") if self.url else sql, values)

    def load(self):
        with self.connection() as db:
            row = self.execute(db, "SELECT data FROM onedesk_streamlit_workspace WHERE id=?", ("demo",)).fetchone()
        if not row:
            return WorkspaceState(initial_state(), None)
        return WorkspaceState({**initial_state(), **json.loads(row[0])}, row[0])

    def save(self, state):
        if not isinstance(state, WorkspaceState):
            raise ValueError("Load the workspace before saving it.")
        data = json.dumps(state, ensure_ascii=False)
        try:
            with self.connection() as db:
                if state.snapshot is None:
                    cursor = self.execute(db, """INSERT INTO onedesk_streamlit_workspace (id,data) VALUES (?,?)
                        ON CONFLICT(id) DO NOTHING""", ("demo", data))
                else:
                    cursor = self.execute(db, """UPDATE onedesk_streamlit_workspace SET data=?
                        WHERE id=? AND data=?""", (data, "demo", state.snapshot))
                if cursor.rowcount != 1:
                    raise WorkspaceConflict()
        except WorkspaceConflict:
            raise
        except Exception:
            raise WorkspaceWriteError() from None
        state.snapshot = data
