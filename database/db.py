import sqlite3
from contextlib import contextmanager
from datetime import datetime
from flask import current_app, g


def get_db():
    if "db" not in g:
        db_path = current_app.config["DATABASE_PATH"]
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        g.db = conn
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


@contextmanager
def db_cursor():
    db = get_db()
    cur = db.cursor()
    try:
        yield cur
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        cur.close()


SCHEMA = """
CREATE TABLE IF NOT EXISTS vehicles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    registration_number TEXT NOT NULL UNIQUE,
    owner_name TEXT,
    vehicle_type TEXT,
    vehicle_model TEXT,
    vehicle_color TEXT,
    contact_number TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS parking_settings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    vehicle_type TEXT NOT NULL UNIQUE,
    hourly_rate REAL NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS parking_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    vehicle_id INTEGER,
    registration_number TEXT NOT NULL,
    entry_time TEXT NOT NULL,
    exit_time TEXT,
    parking_duration REAL,
    parking_fee REAL,
    status TEXT NOT NULL DEFAULT 'ACTIVE',
    FOREIGN KEY(vehicle_id) REFERENCES vehicles(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS recognition_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    registration_number TEXT,
    detection_time TEXT NOT NULL,
    confidence REAL,
    plate_image_path TEXT,
    vehicle_status TEXT,
    processing_time REAL,
    source_type TEXT DEFAULT 'image',
    notes TEXT
);

CREATE INDEX IF NOT EXISTS idx_vehicles_reg ON vehicles(registration_number);
CREATE INDEX IF NOT EXISTS idx_sessions_reg_status ON parking_sessions(registration_number, status);
CREATE INDEX IF NOT EXISTS idx_history_time ON recognition_history(detection_time);
"""


def init_db(app):
    with app.app_context():
        db = get_db()
        db.executescript(SCHEMA)
        _seed_defaults(db)
        db.commit()
    app.teardown_appcontext(close_db)


def _seed_defaults(db):
    defaults = current_app.config.get("DEFAULT_HOURLY_RATES", {})
    for vehicle_type, rate in defaults.items():
        db.execute(
            "INSERT OR IGNORE INTO parking_settings(vehicle_type, hourly_rate) VALUES (?, ?)",
            (vehicle_type, float(rate)),
        )


def now_iso():
    return datetime.now().isoformat(timespec="seconds")
