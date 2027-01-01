import sqlite3
from datetime import datetime, timezone

def init_db():
    conn = sqlite3.connect("state.db")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS repos (
            url TEXT PRIMARY KEY,
            source TEXT NOT NULL,
            name TEXT NOT NULL,
            last_release TEXT,
            last_release_date TEXT,
            last_commit TEXT,
            watch_commits INTEGER DEFAULT 0,
            added_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS processed_messages (
            update_id INTEGER PRIMARY KEY
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS meta (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    """)
    conn.commit()
    return conn

def add_repo(conn, url, source, name):
    conn.execute(
        "INSERT OR IGNORE INTO repos (url, source, name, added_at) VALUES (?, ?, ?, ?)",
        (url, source, name, datetime.now(timezone.utc).isoformat()),
    )
    conn.commit()

def remove_repo(conn, url):
    cur = conn.execute("DELETE FROM repos WHERE url = ?", (url,))
    conn.commit()
    return cur.rowcount > 0

def list_repos(conn):
    return conn.execute("SELECT url, source, name, last_release, last_commit, watch_commits FROM repos").fetchall()

def get_repos(conn):
    return conn.execute("SELECT url, source, name, last_release, last_commit, watch_commits FROM repos").fetchall()

def update_release(conn, url, tag, date):
    conn.execute("UPDATE repos SET last_release = ?, last_release_date = ? WHERE url = ?", (tag, date, url))
    conn.commit()

def update_commit(conn, url, sha):
    conn.execute("UPDATE repos SET last_commit = ? WHERE url = ?", (sha, url))
    conn.commit()

def set_watch_commits(conn, url, enabled):
    conn.execute("UPDATE repos SET watch_commits = ? WHERE url = ?", (1 if enabled else 0, url))
    conn.commit()


def get_workflow_hash(conn):
    row = conn.execute("SELECT value FROM meta WHERE key = 'workflow_hash'").fetchone()
    return row[0] if row else None

def set_workflow_hash(conn, h):
    conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('workflow_hash', ?)", (h,))
    conn.commit()
