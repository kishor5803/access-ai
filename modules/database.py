import os, sqlite3
from flask import current_app

def get_connection():
    db_path = current_app.config["DATABASE"]
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    conn = get_connection()
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS users(
      id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
      password_hash TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'student', created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS lectures(
      id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, language TEXT DEFAULT 'en-IN',
      transcript TEXT DEFAULT '', summary TEXT DEFAULT '', teacher_id INTEGER,
      is_published INTEGER DEFAULT 1, created_at TEXT NOT NULL,
      FOREIGN KEY(teacher_id) REFERENCES users(id)
    );
    """)
    # Create a local demonstration administrator only when no admin exists.
    admin = conn.execute("SELECT id FROM users WHERE role='admin' LIMIT 1").fetchone()
    if not admin:
        from werkzeug.security import generate_password_hash
        conn.execute("INSERT INTO users(name,email,password_hash,role,created_at) VALUES(?,?,?,?,datetime('now'))",
                     ("ACCESS-AI Admin", "admin@accessai.local", generate_password_hash("ChangeMe123!"), "admin"))
    conn.commit()
    conn.close()

def query_db(sql, args=(), one=False):
    conn = get_connection()
    cur = conn.execute(sql, args)
    rows = cur.fetchall()
    conn.close()
    if one:
        return rows[0] if rows else None
    return rows

def execute_db(sql, args=()):
    conn = get_connection()
    cur = conn.execute(sql, args)
    conn.commit()
    last_id = cur.lastrowid
    conn.close()
    return last_id
