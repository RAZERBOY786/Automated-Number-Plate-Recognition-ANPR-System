"""Model loading/configuration for vehicle detection.

The runtime detector implementation lives in `detection.vehicle_detector.VehicleDetector`.
This module exists to match the project structure and provide a clear extension point.
"""
from detection.vehicle_detector import VehicleDetector

__all__ = ["VehicleDetector"]
