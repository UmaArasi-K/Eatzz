import math

EARTH_RADIUS_KM = 6371.0
TRAVEL_MINUTES_PER_KM = 3

Coordinates = tuple[float, float]


def haversine_km(origin: Coordinates, destination: Coordinates) -> float:
    origin_latitude, origin_longitude = map(math.radians, origin)
    destination_latitude, destination_longitude = map(math.radians, destination)
    half_chord = (
        math.sin((destination_latitude - origin_latitude) / 2) ** 2
        + math.cos(origin_latitude)
        * math.cos(destination_latitude)
        * math.sin((destination_longitude - origin_longitude) / 2) ** 2
    )
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(half_chord))


def delivery_eta_minutes(prep_minutes: int, restaurant: Coordinates, customer: Coordinates) -> int:
    return math.ceil(prep_minutes + haversine_km(restaurant, customer) * TRAVEL_MINUTES_PER_KM)
