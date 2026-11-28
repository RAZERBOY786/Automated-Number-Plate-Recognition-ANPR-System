from .db import get_db, now_iso


def normalize_registration(reg: str) -> str:
    return "".join(ch for ch in (reg or "").upper() if ch.isalnum())


def create_vehicle(data):
    db = get_db()
    reg = normalize_registration(data["registration_number"])
    cur = db.execute(
        """
        INSERT INTO vehicles(registration_number, owner_name, vehicle_type, vehicle_model, vehicle_color, contact_number, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            reg,
            (data.get("owner_name") or "").strip(),
            (data.get("vehicle_type") or "").strip(),
            (data.get("vehicle_model") or "").strip(),
            (data.get("vehicle_color") or "").strip(),
            (data.get("contact_number") or "").strip(),
            now_iso(),
        ),
    )
    db.commit()
    return cur.lastrowid


def update_vehicle(vehicle_id, data):
    db = get_db()
    reg = normalize_registration(data["registration_number"])
    db.execute(
        """
        UPDATE vehicles SET registration_number=?, owner_name=?, vehicle_type=?, vehicle_model=?, vehicle_color=?, contact_number=?
        WHERE id=?
        """,
        (
            reg,
            (data.get("owner_name") or "").strip(),
            (data.get("vehicle_type") or "").strip(),
            (data.get("vehicle_model") or "").strip(),
            (data.get("vehicle_color") or "").strip(),
            (data.get("contact_number") or "").strip(),
            vehicle_id,
        ),
    )
    db.commit()


def delete_vehicle(vehicle_id):
    db = get_db()
    db.execute("DELETE FROM vehicles WHERE id=?", (vehicle_id,))
    db.commit()


def get_vehicle_by_id(vehicle_id):
    db = get_db()
    row = db.execute("SELECT * FROM vehicles WHERE id=?", (vehicle_id,)).fetchone()
    return dict(row) if row else None


def get_vehicle_by_registration(registration_number):
    db = get_db()
    reg = normalize_registration(registration_number)
    row = db.execute("SELECT * FROM vehicles WHERE registration_number=?", (reg,)).fetchone()
    return dict(row) if row else None


def list_vehicles(search=""):
    db = get_db()
    if search:
        q = f"%{normalize_registration(search)}%"
        rows = db.execute(
            "SELECT * FROM vehicles WHERE registration_number LIKE ? OR UPPER(owner_name) LIKE UPPER(?) ORDER BY created_at DESC",
            (q, f"%{search}%"),
        ).fetchall()
    else:
        rows = db.execute("SELECT * FROM vehicles ORDER BY created_at DESC").fetchall()
    return [dict(r) for r in rows]


def count_vehicles():
    db = get_db()
    row = db.execute("SELECT COUNT(*) AS c FROM vehicles").fetchone()
    return row["c"] if row else 0
