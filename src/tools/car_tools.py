"""
GrabCar tools for "Sudden Major Traffic Obstruction".
Uses tomtom_client (mock-safe if no API key).
"""
import time
from typing import Dict, Any, Tuple, List
from src.tools import tomtom_client

Origin = Tuple[float, float]
Destination = Tuple[float, float]

def check_traffic(origin: Origin, destination: Destination) -> Dict[str, Any]:
    res = tomtom_client.get_traffic_delay(origin, destination)
    delay = int(res.get("traffic_delay_minutes", 0) or 0)
    if delay >= 20:
        status = "major_accident"
    elif delay >= 5:
        status = "minor_delay"
    else:
        status = "clear"
    return {
        "action": "check_traffic",
        "origin": origin,
        "destination": destination,
        "traffic_delay_minutes": delay,
        "status": status,
        "timestamp": int(time.time())
    }

def calculate_alternative_route(origin: Origin, destination: Destination) -> Dict[str, Any]:
    route = tomtom_client.get_route_eta(origin, destination)
    summary = f"ETA {route.get('eta_minutes', '?')} min, distance {route.get('distance_km', '?')} km"
    key_points = [
        {"label": "Start", "lat": origin[0], "lon": origin[1]},
        {"label": "Midpoint", "lat": (origin[0] + destination[0]) / 2.0, "lon": (origin[1] + destination[1]) / 2.0},
        {"label": "End", "lat": destination[0], "lon": destination[1]},
    ]
    return {
        "action": "calculate_alternative_route",
        "summary": summary,
        "eta_minutes": route.get("eta_minutes"),
        "distance_km": route.get("distance_km"),
        "traffic_delay_minutes": route.get("traffic_delay_minutes", 0),
        "key_points": key_points,
        "timestamp": int(time.time())
    }

def notify_passenger_and_driver(route: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "action": "notify_passenger_and_driver",
        "message": f"New route selected → {route.get('summary', 'Details unavailable')}",
        "timestamp": int(time.time())
    }

def handle_major_traffic_obstruction(origin: Origin, destination: Destination) -> Dict[str, Any]:
    trace: List[Dict[str, Any]] = []
    traffic = check_traffic(origin, destination); trace.append(traffic)
    if traffic["status"] == "major_accident":
        alt = calculate_alternative_route(origin, destination); trace.append(alt)
        note = notify_passenger_and_driver(alt); trace.append(note)
        result = {"status": "rerouted", "summary": alt.get("summary"), "eta_minutes": alt.get("eta_minutes"), "distance_km": alt.get("distance_km")}
    else:
        result = {"status": "continue_on_route", "traffic_delay_minutes": traffic.get("traffic_delay_minutes", 0)}
    return {"origin": origin, "destination": destination, "resolution": result, "trace": trace, "timestamp": int(time.time())}
