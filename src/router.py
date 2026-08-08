"""
router.py
Basic route optimization logic for independent delivery drivers.
Calculates delivery order based on distance from the driver's current location.
"""

import math


def calculate_distance(point_a, point_b):
    """
    Calculate the straight-line (Euclidean) distance between two points.
    Each point is a tuple: (latitude, longitude)
    """
    x1, y1 = point_a
    x2, y2 = point_b
    return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)


def optimize_route(start_location, deliveries):
    """
    Sorts a list of deliveries by proximity to the starting location,
    using a simple nearest-neighbor approach.

    Parameters:
        start_location (tuple): (latitude, longitude) of the driver's start point.
        deliveries (list): list of dicts, each with 'id', 'address', and 'location'.

    Returns:
        list: deliveries reordered by optimized route.
    """
    remaining = deliveries.copy()
    route = []
    current_location = start_location

    while remaining:
        nearest = min(
            remaining,
            key=lambda d: calculate_distance(current_location, d["location"])
        )
        route.append(nearest)
        current_location = nearest["location"]
        remaining.remove(nearest)

    return route


if __name__ == "__main__":
    # Example data for testing
    driver_start = (4.6097, -74.0817)  # Example: Bogotá coordinates

    deliveries = [
        {"id": 1, "address": "Calle 10 #5-20", "location": (4.6015, -74.0705)},
        {"id": 2, "address": "Carrera 7 #45-10", "location": (4.6280, -74.0650)},
        {"id": 3, "address": "Avenida 68 #20-30", "location": (4.6520, -74.0940)},
    ]

    optimized_route = optimize_route(driver_start, deliveries)

    print("Optimized delivery route:")
    for stop_number, delivery in enumerate(optimized_route, start=1):
        print(f"{stop_number}. Delivery #{delivery['id']} - {delivery['address']}")