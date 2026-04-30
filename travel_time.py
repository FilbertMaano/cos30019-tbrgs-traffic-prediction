"""
travel_time.py
--------------
Converts predicted traffic flow (vehicles/hour) to travel time (seconds).

Formula: flow = A*speed^2 + B*speed  where A=-1.4648375, B=93.75
(from assignment spec Traffic Flow to Travel Time Conversion v1.0)

Two regimes:
  Under capacity (flow <= 1500 veh/hr): green curve → high speed
  Over  capacity (flow >  1500 veh/hr): red curve   → low speed

Speed capped at 60 km/hr (speed limit).
30-second intersection delay added per edge.
"""

import math

A = -1.4648375
B = 93.75
CAPACITY_FLOW = 1500    # veh/hr
SPEED_LIMIT = 60        # km/hr
INTERSECTION_DELAY = 30 # seconds
EARTH_RADIUS_KM = 6371.0


def flow_to_speed(flow_veh_per_hour: float) -> float:
    """
    Convert traffic flow (veh/hr) to speed (km/hr) using the
    quadratic fundamental diagram from the assignment spec.

    flow = A*speed^2 + B*speed
    => speed = (-B ± sqrt(B^2 + 4*A*flow)) / (2*A)

    Since A is negative:
      - Minus root → larger (higher) speed → under capacity (green curve)
      - Plus  root → smaller (lower) speed → over capacity  (red curve)

    Speed is capped at SPEED_LIMIT (60 km/hr).
    """
    flow = max(0.0, flow_veh_per_hour)
    disc = B ** 2 + 4 * A * flow
    if disc < 0:
        disc = 0.0
    sqrt_disc = math.sqrt(disc)

    if flow <= CAPACITY_FLOW:
        # Under capacity → minus root → higher speed
        speed = (-B - sqrt_disc) / (2 * A)
    else:
        # Over capacity → plus root → lower speed
        speed = (-B + sqrt_disc) / (2 * A)

    return max(1.0, min(speed, SPEED_LIMIT))


def haversine_distance_km(lat1, lon1, lat2, lon2) -> float:
    """Straight-line distance between two GPS coordinates (km)."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlam/2)**2
    return EARTH_RADIUS_KM * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))


def calculate_travel_time(flow_veh_per_hour, lat1, lon1, lat2, lon2) -> float:
    """
    Estimate travel time (seconds) between two SCATS sites.
    time = (distance / speed) * 3600 + intersection_delay
    """
    speed = flow_to_speed(flow_veh_per_hour)
    dist = haversine_distance_km(lat1, lon1, lat2, lon2)
    return (dist / speed) * 3600 + INTERSECTION_DELAY


def flow_15min_to_hourly(flow_15min: float) -> float:
    """Convert 15-minute traffic count to vehicles per hour."""
    return flow_15min * 4


if __name__ == "__main__":
    print("=== Travel Time Sanity Checks ===")
    print(f"Flow=0 veh/hr    → speed={flow_to_speed(0):.1f} km/hr   (expect 60.0)")
    print(f"Flow=351 veh/hr  → speed={flow_to_speed(351):.1f} km/hr  (expect ~60.0)")
    print(f"Flow=1500 veh/hr → speed={flow_to_speed(1500):.1f} km/hr  (expect ~32.0)")
    print(f"Flow=2000 veh/hr → speed={flow_to_speed(2000):.1f} km/hr  (expect <32.0)")
    print(f"Flow=500 veh/hr  → speed={flow_to_speed(500):.1f} km/hr  (expect ~58)")
    tt = calculate_travel_time(500, -37.8519, 145.0943, -37.8152, 145.0266)
    print(f"\nSite 2000→3002: {tt:.0f}s ({tt/60:.1f} min) at 500 veh/hr")
