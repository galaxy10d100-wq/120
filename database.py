"""
طبقة قاعدة البيانات — SQLite حقيقية (ملف واحد على القرص، دائم وليس مؤقتًا في المتصفح)
يمكن لاحقًا استبدالها بـ PostgreSQL دون تغيير باقي الكود كثيرًا، لأن الاستعلامات هنا بسيطة ومعزولة.
"""
import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kawdak.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """ينشئ الجداول إن لم تكن موجودة. آمن الاستدعاء المتكرر (CREATE TABLE IF NOT EXISTS)."""
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            request_type TEXT NOT NULL CHECK(request_type IN ('customer','merchant')),
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            city TEXT NOT NULL,
            category TEXT,
            details TEXT,
            status TEXT NOT NULL DEFAULT 'new' CHECK(status IN ('new','contacted','completed','cancelled')),
            created_at TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS merchants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            city TEXT NOT NULL,
            category TEXT,
            status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','active','inactive')),
            created_at TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


def now_iso():
    return datetime.utcnow().isoformat()
