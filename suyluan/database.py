import json
import sqlite3
from datetime import datetime, timezone
from flask import current_app, g


def now():
    return datetime.now(timezone.utc).isoformat()


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"], timeout=15)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db


def close_db(_error=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


SCHEMA = """
CREATE TABLE IF NOT EXISTS workspaces (
 id TEXT PRIMARY KEY, profile TEXT NOT NULL DEFAULT '{}', draft TEXT,
 imported INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS atoms (
 id TEXT PRIMARY KEY, kind TEXT NOT NULL, body TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS rules (
 workspace_id TEXT NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
 id TEXT NOT NULL, body TEXT NOT NULL, PRIMARY KEY(workspace_id,id)
);
CREATE TABLE IF NOT EXISTS devices (
 workspace_id TEXT NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
 id TEXT NOT NULL, body TEXT NOT NULL, PRIMARY KEY(workspace_id,id)
);
CREATE TABLE IF NOT EXISTS diagnoses (
 workspace_id TEXT NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
 id TEXT NOT NULL, body TEXT NOT NULL, created_at TEXT NOT NULL,
 PRIMARY KEY(workspace_id,id)
);
CREATE INDEX IF NOT EXISTS diagnoses_workspace_date ON diagnoses(workspace_id,created_at DESC);
"""


def initialize(catalog):
    connection = db()
    connection.execute("PRAGMA journal_mode=WAL")
    connection.executescript(SCHEMA)
    for kind in ("propositions", "conclusions"):
        for atom in catalog[kind]:
            # catalog.json là nguồn chuẩn: cập nhật mệnh đề cũ khi tri thức được sửa.
            connection.execute("INSERT INTO atoms(id,kind,body) VALUES(?,?,?) "
                               "ON CONFLICT(id) DO UPDATE SET kind=excluded.kind, body=excluded.body",
                               (atom["id"], kind, encode(atom)))
    connection.commit()


def ensure_workspace(workspace, rules):
    connection = db()
    if connection.execute("SELECT id FROM workspaces WHERE id=?", (workspace,)).fetchone():
        return
    with connection:
        connection.execute("INSERT INTO workspaces(id,created_at) VALUES(?,?)", (workspace, now()))
        connection.executemany("INSERT INTO rules(workspace_id,id,body) VALUES(?,?,?)",
                               [(workspace, r["id"], encode(r)) for r in rules])


def documents(table, workspace):
    if table not in ("rules", "devices", "diagnoses"):
        raise ValueError("Unknown table")
    order = " ORDER BY created_at DESC, id" if table == "diagnoses" else " ORDER BY rowid"
    return [json.loads(row["body"]) for row in db().execute(
        f"SELECT body FROM {table} WHERE workspace_id=?" + order, (workspace,))]


def document(table, workspace, key):
    if table not in ("rules", "devices", "diagnoses"):
        raise ValueError("Unknown table")
    row = db().execute(f"SELECT body FROM {table} WHERE workspace_id=? AND id=?", (workspace, key)).fetchone()
    return json.loads(row["body"]) if row else None


def put_document(table, workspace, value):
    if table == "diagnoses":
        db().execute("INSERT INTO diagnoses(workspace_id,id,body,created_at) VALUES(?,?,?,?) "
                     "ON CONFLICT(workspace_id,id) DO UPDATE SET body=excluded.body",
                     (workspace, value["id"], encode(value), value["date"]))
    elif table in ("rules", "devices"):
        db().execute(f"INSERT INTO {table}(workspace_id,id,body) VALUES(?,?,?) "
                     "ON CONFLICT(workspace_id,id) DO UPDATE SET body=excluded.body",
                     (workspace, value["id"], encode(value)))
    else:
        raise ValueError("Unknown table")
