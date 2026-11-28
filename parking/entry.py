from database.parking_repository import create_entry


def record_entry(registration_number, vehicle_type=None):
    return create_entry(registration_number, vehicle_type=vehicle_type)
