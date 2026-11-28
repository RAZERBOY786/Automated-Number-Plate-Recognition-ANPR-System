from datetime import datetime
from .db import get_db, now_iso
from .vehicle_repository import get_vehicle_by_registration, normalize_registration


def get_hourly_rate(vehicle_type):
    db = get_db()
    row = db.execute("SELECT hourly_rate FROM parking_settings WHERE vehicle_type=?", (vehicle_type or "Other",)).fetchone()
    if row:
        return float(row["hourly_rate"])
    row = db.execute("SELECT hourly_rate FROM parking_settings WHERE vehicle_type='Other'").fetchone()
    return float(row["hourly_rate"]) if row else 40.0


def list_parking_settings():
    db = get_db()
    rows = db.execute("SELECT * FROM parking_settings ORDER BY vehicle_type").fetchall()
    return [dict(r) for r in rows]


def upsert_parking_rate(vehicle_type, hourly_rate):
    db = get_db()
    db.execute(
        "INSERT INTO parking_settings(vehicle_type, hourly_rate) VALUES (?, ?) "
        "ON CONFLICT(vehicle_type) DO UPDATE SET hourly_rate=excluded.hourly_rate",
        (vehicle_type, float(hourly_rate)),
    )
    db.commit()


def get_active_session(registration_number):
    db = get_db()
    reg = normalize_registration(registration_number)
    row = db.execute(
        "SELECT * FROM parking_sessions WHERE registration_number=? AND status='ACTIVE' ORDER BY entry_time DESC LIMIT 1",
        (reg,),
    ).fetchone()
    return dict(row) if row else None


def create_entry(registration_number, vehicle_type=None):
    reg = normalize_registration(registration_number)
    active = get_active_session(reg)
    if active:
        return active, False, "Active parking session already exists for this vehicle."
    vehicle = get_vehicle_by_registration(reg)
    db = get_db()
    cur = db.execute(
        """
        INSERT INTO parking_sessions(vehicle_id, registration_number, entry_time, status)
        VALUES (?, ?, ?, 'ACTIVE')
        """,
        (vehicle["id"] if vehicle else None, reg, now_iso()),
    )
    db.commit()
    session = get_session(cur.lastrowid)
    return session, True, "Entry recorded."


def complete_exit(registration_number):
    reg = normalize_registration(registration_number)
    active = get_active_session(reg)
    if not active:
        return None, False, "No active parking session found for this vehicle."
    entry_time = datetime.fromisoformat(active["entry_time"])
    exit_time = datetime.now()
    duration_hours = max((exit_time - entry_time).total_seconds() / 3600.0, 0.0)
    vehicle = get_vehicle_by_registration(reg)
    vehicle_type = vehicle["vehicle_type"] if vehicle and vehicle.get("vehicle_type") else "Other"
    rate = get_hourly_rate(vehicle_type)
    # Charge at least 1 hour for simplicity; configurable in future.
    billable_hours = max(1.0, round(duration_hours + 0.4999)) if duration_hours > 0 else 1.0
    fee = round(billable_hours * rate, 2)
    db = get_db()
    db.execute(
        """
        UPDATE parking_sessions SET exit_time=?, parking_duration=?, parking_fee=?, status='COMPLETED'
        WHERE id=?
        """,
        (exit_time.isoformat(timespec="seconds"), round(duration_hours, 2), fee, active["id"]),
    )
    db.commit()
    return get_session(active["id"]), True, "Exit recorded."


def get_session(session_id):
    db = get_db()
    row = db.execute("SELECT * FROM parking_sessions WHERE id=?", (session_id,)).fetchone()
    return dict(row) if row else None


def list_sessions(status=None, search=""):
    db = get_db()
    sql = "SELECT ps.*, v.owner_name, v.vehicle_type FROM parking_sessions ps LEFT JOIN vehicles v ON ps.vehicle_id=v.id"
    conds = []
    params = []
    if status:
        conds.append("ps.status=?")
        params.append(status)
    if search:
        conds.append("ps.registration_number LIKE ?")
        params.append(f"%{normalize_registration(search)}%")
    if conds:
        sql += " WHERE " + " AND ".join(conds)
    sql += " ORDER BY ps.entry_time DESC"
    rows = db.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


def add_recognition_history(registration_number, confidence, plate_image_path, vehicle_status, processing_time, source_type="image", notes=""):
    db = get_db()
    db.execute(
        """
        INSERT INTO recognition_history(registration_number, detection_time, confidence, plate_image_path, vehicle_status, processing_time, source_type, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            normalize_registration(registration_number) if registration_number else None,
            now_iso(),
            float(confidence) if confidence is not None else None,
            plate_image_path,
            vehicle_status,
            float(processing_time) if processing_time is not None else None,
            source_type,
            notes,
        ),
    )
    db.commit()


def list_history(limit=100, search="", status=""):
    db = get_db()
    sql = "SELECT * FROM recognition_history"
    conds = []
    params = []
    if search:
        conds.append("registration_number LIKE ?")
        params.append(f"%{normalize_registration(search)}%")
    if status:
        conds.append("vehicle_status = ?")
        params.append(status)
    if conds:
        sql += " WHERE " + " AND ".join(conds)
    sql += " ORDER BY detection_time DESC LIMIT ?"
    params.append(int(limit))
    rows = db.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


def dashboard_stats():
    db = get_db()
    def one(q, args=()):
        r = db.execute(q, args).fetchone()
        return list(r)[0] if r else 0

    today = datetime.now().date().isoformat()
    stats = {
        "total_registered_vehicles": one("SELECT COUNT(*) FROM vehicles"),
        "total_detected": one("SELECT COUNT(*) FROM recognition_history"),
        "currently_parked": one("SELECT COUNT(*) FROM parking_sessions WHERE status='ACTIVE'"),
        "today_entries": one("SELECT COUNT(*) FROM parking_sessions WHERE date(entry_time)=?", (today,)),
        "today_exits": one("SELECT COUNT(*) FROM parking_sessions WHERE status='COMPLETED' AND date(exit_time)=?", (today,)),
        "registered_hits": one("SELECT COUNT(*) FROM recognition_history WHERE vehicle_status='REGISTERED VEHICLE'"),
        "unregistered_hits": one("SELECT COUNT(*) FROM recognition_history WHERE vehicle_status='UNREGISTERED VEHICLE'"),
        "total_revenue": one("SELECT COALESCE(SUM(parking_fee),0) FROM parking_sessions WHERE status='COMPLETED'") or 0,
    }
    recent = db.execute("SELECT * FROM recognition_history ORDER BY detection_time DESC LIMIT 8").fetchall()
    stats["recent"] = [dict(r) for r in recent]
    return stats
