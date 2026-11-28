from database.parking_repository import get_hourly_rate


def calculate_fee(vehicle_type: str, duration_hours: float) -> float:
    rate = get_hourly_rate(vehicle_type)
    billable_hours = max(1.0, round(duration_hours + 0.4999)) if duration_hours > 0 else 1.0
    return round(billable_hours * rate, 2)
