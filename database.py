
import sqlite3
from config import DATABASE_PATH
from pathlib import Path


def connect():
    Path(DATABASE_PATH).parent.mkdir(
        parents=True, exist_ok=True
    )
    db = sqlite3.connect(DATABASE_PATH, timeout=30)
    db.row_factory = sqlite3.Row
    return db


def init_db():
    with connect() as db:
        db.execute("""
        CREATE TABLE IF NOT EXISTS channels(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id TEXT UNIQUE NOT NULL,
            username TEXT,
            title TEXT NOT NULL,
            auto_mode INTEGER DEFAULT 0,
            service TEXT DEFAULT 'promotion',
            quantity INTEGER DEFAULT 200,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)

        db.execute("""
        CREATE TABLE IF NOT EXISTS posts(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            channel_id INTEGER NOT NULL,
            message_id INTEGER NOT NULL,
            post_url TEXT,
            status TEXT DEFAULT 'detected',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(channel_id, message_id)
        )
        """)

        db.execute("""
        CREATE TABLE IF NOT EXISTS orders(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id INTEGER,
            service TEXT,
            quantity INTEGER,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)


def add_channel(chat_id, username, title):
    with connect() as db:
        db.execute("""
        INSERT INTO channels(chat_id, username, title)
        VALUES(?,?,?)
        ON CONFLICT(chat_id) DO UPDATE SET
        username=excluded.username,
        title=excluded.title
        """, (str(chat_id), username, title))


def get_channels():
    with connect() as db:
        return db.execute(
            "SELECT * FROM channels ORDER BY id"
        ).fetchall()


def get_channel(channel_id):
    with connect() as db:
        return db.execute(
            "SELECT * FROM channels WHERE id=?",
            (channel_id,)
        ).fetchone()


def set_auto(channel_id, enabled):
    with connect() as db:
        db.execute(
            "UPDATE channels SET auto_mode=? WHERE id=?",
            (int(enabled), channel_id)
        )


def set_service(channel_id, service, quantity):
    with connect() as db:
        db.execute("""
        UPDATE channels SET service=?, quantity=?
        WHERE id=?
        """, (service, quantity, channel_id))


def remove_channel(channel_id):
    with connect() as db:
        db.execute(
            "DELETE FROM channels WHERE id=?",
            (channel_id,)
        )


def save_post(channel_id, message_id, url):
    with connect() as db:
        try:
            cur = db.execute("""
            INSERT INTO posts(channel_id,message_id,post_url)
            VALUES(?,?,?)
            """, (channel_id, message_id, url))
            return cur.lastrowid
        except sqlite3.IntegrityError:
            return None


def add_order(post_id, service, quantity):
    with connect() as db:
        cur = db.execute("""
        INSERT INTO orders(post_id,service,quantity)
        VALUES(?,?,?)
        """, (post_id, service, quantity))
        return cur.lastrowid


def recent_orders():
    with connect() as db:
        return db.execute("""
        SELECT orders.*, posts.post_url
        FROM orders LEFT JOIN posts
        ON orders.post_id=posts.id
        ORDER BY orders.id DESC LIMIT 20
        """).fetchall()
