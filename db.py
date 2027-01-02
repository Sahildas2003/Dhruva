"""Opens Dhruva's notebook (the database).
On your Mac it is one small file. On the public website it is an online Postgres database, because a free host
can throw files away at any restart. The rest of the code doesn't need to know which one it is talking to."""
import os
import sqlite3
from pathlib import Path
import streamlit as st

# This file lives outside the project folder, so it can never be uploaded to GitHub
DB_PATH = Path(os.getenv("DHRUVA_DB", Path.home() / ".dhruva" / "dhruva.db"))

TABLES = [
    'CREATE TABLE IF NOT EXISTS cloud_commands ("user" TEXT NOT NULL, number TEXT NOT NULL, data TEXT NOT NULL, PRIMARY KEY ("user", number))',
    'CREATE TABLE IF NOT EXISTS cloud_applications ("user" TEXT NOT NULL, number TEXT NOT NULL, url TEXT NOT NULL, state TEXT NOT NULL, data TEXT NOT NULL, created DOUBLE PRECISION NOT NULL, updated DOUBLE PRECISION NOT NULL, lease_token TEXT, lease_until DOUBLE PRECISION, PRIMARY KEY ("user", number))',
    # One form is filled in at a time for each person. A job that waits for an answer doesn't hold up the others
    "DROP INDEX IF EXISTS cloud_one_active_per_account",
    "CREATE UNIQUE INDEX IF NOT EXISTS cloud_one_running_per_account ON cloud_applications (\"user\") WHERE state = 'running'",
    'CREATE TABLE IF NOT EXISTS schedules ("user" TEXT PRIMARY KEY, data TEXT NOT NULL)',
    'CREATE TABLE IF NOT EXISTS schedule_runs ("user" TEXT NOT NULL, day TEXT NOT NULL, data TEXT NOT NULL, PRIMARY KEY ("user", day))',
    'CREATE TABLE IF NOT EXISTS answers ("user" TEXT PRIMARY KEY, data TEXT NOT NULL, updated TEXT NOT NULL)',
    'CREATE TABLE IF NOT EXISTS profiles ("user" TEXT PRIMARY KEY, data TEXT NOT NULL, updated TEXT NOT NULL)',
    "CREATE TABLE IF NOT EXISTS people (email TEXT, way TEXT, name TEXT, salt TEXT, password TEXT, joined TEXT, PRIMARY KEY (email, way))",
    "CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY, email TEXT NOT NULL, ends DOUBLE PRECISION NOT NULL)",
    "CREATE TABLE IF NOT EXISTS password_resets (token TEXT PRIMARY KEY, email TEXT NOT NULL, ends DOUBLE PRECISION NOT NULL)",
    "CREATE TABLE IF NOT EXISTS signed_out (email TEXT PRIMARY KEY)",
    "CREATE TABLE IF NOT EXISTS tries (email TEXT NOT NULL, at DOUBLE PRECISION NOT NULL)",
    'CREATE TABLE IF NOT EXISTS applications ("user" TEXT NOT NULL, url TEXT NOT NULL, data TEXT NOT NULL, updated TEXT NOT NULL, PRIMARY KEY ("user", url))',
    'CREATE TABLE IF NOT EXISTS ai_global (day TEXT PRIMARY KEY, times INTEGER NOT NULL)',
    'CREATE TABLE IF NOT EXISTS ai_use ("user" TEXT NOT NULL, day TEXT NOT NULL, times INTEGER NOT NULL, PRIMARY KEY ("user", day))',
]


def secret(name):
    # A private value: from .env on your Mac, or from the host's "Secrets" box on the public website
    value = os.getenv(name)
    if value:
        return value
    try:
        return st.secrets.get(name)
    except Exception:
        return None


def already_there():
    # The errors that mean "this row exists already", for both kinds of database
    try:
        import psycopg
        return (sqlite3.IntegrityError, psycopg.IntegrityError)
    except ImportError:
        return (sqlite3.IntegrityError,)


@st.cache_resource(show_spinner=False)
def online_pool(url):
    # A few open lines to the online database, shared by all visitors. Opening a new one each time is slow
    from psycopg_pool import ConnectionPool
    pool = ConnectionPool(url, min_size=1, max_size=6, timeout=20, check=ConnectionPool.check_connection,
                          kwargs={"prepare_threshold": None}, open=True)
    with pool.connection() as line:
        for table in TABLES:
            line.execute(table)
    return pool


class Online:
    # Looks like sqlite from the outside, but talks to Postgres
    def __init__(self, pool):
        self.pool, self.line = pool, pool.getconn()

    def execute(self, words, values=()):
        return self.line.execute(words.replace("?", "%s"), values)

    def commit(self):
        self.line.commit()

    def close(self):
        if self.line is not None:
            self.line.rollback()          # nothing half-done stays behind
            self.pool.putconn(self.line)
            self.line = None


def open_db():
    url = secret("DATABASE_URL")
    if url:
        return Online(online_pool(url))
    if os.getenv("K_SERVICE") or os.getenv("DHRUVA_HOSTED") == "1":
        raise RuntimeError("Configure DATABASE_URL for persistent Cloud Run storage.")
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH)
    for table in TABLES:
        db.execute(table)
    return db
