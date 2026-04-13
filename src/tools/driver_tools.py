"""
src/tools/driver_tools.py

Final driver tools for Project Synapse.

Provides:
- reroute_driver()              -> concise reroute summary
- assign_driver_task()          -> assign temporary task
- calculate_alternative_routes()-> main + alternative route summaries (calls TomTom with alternatives)
- optimize_driver_route()       -> waypoint optimization (uses tomtom_client)
- get_route_matrix()            -> matrix between origins/dests (uses tomtom_client)
- get_live_traffic_nearby()     -> traffic snapshot
- get_nearby_merchants_for_driver()-> helper to find alt merchants near driver
- exonerate_driver()            -> dispute helper
- small helper: _summarize_route()
"""

import time
import requests
from typing import Dict, Any, Tuple, List

from src.tools import tomtom_client

# convenience references
TOMTOM_KEY = getattr(tomtom_client, "TOMTOM_KEY", "")
TOMTOM_BASE = getattr(tomtom_client, "TOMTOM_BASE", "https://api.tomtom.com")


# -------------------------
# Helpers
# -------------------------
def _summarize_route_raw(route_raw: Dict[str, Any]) -> Dict[str, Any]:
    """Return compact summary from a TomTom route object (one element of 'routes')."""
    summary = route_raw.get("summary", {})
    length_m = summary.get("lengthInMeters", 0)
    travel_s = summary.get("travelTimeInSeconds", 0)
    delay_s = summary.get("trafficDelayInSeconds", 0) or 0
    legs = route_raw.get("legs", [])

    return {
        "distance_km": round(length_m / 1000, 2),
        "eta_minutes": int(travel_s / 60) if travel_s else None,
        "traffic_delay_minutes": int(delay_s / 60),
        # geometry: legs[0].points - keep it (UI may render polyline)
        "geometry": legs[0].get("points", []) if legs else [],
        "raw_summary": summary,
    }


# -------------------------
# Public API (driver tools)
# -------------------------
def reroute_driver(driver_id: str, new_destination: Tuple[float, float], current_location: Tuple[float, float]) -> Dict[str, Any]:
    """
    Reroute a driver and return a compact actionable summary (no raw dumps).
    """
    route = tomtom_client.get_route_eta(current_location, new_destination)
    return {
        "driver_id": driver_id,
        "action": "rerouted",
        "eta_minutes": route.get("eta_minutes"),
        "distance_km": route.get("distance_km"),
        "new_destination": {"lat": round(new_destination[0], 6), "lon": round(new_destination[1], 6)},
        "timestamp": int(time.time())
    }


def assign_driver_task(driver_id: str, task: str) -> Dict[str, Any]:
    """Assign a short/temporary task to a driver (simulated)."""
    return {
        "driver_id": driver_id,
        "task": task,
        "status": "in_progress",
        "assigned_at": int(time.time())
    }


def calculate_alternative_routes(origin: Tuple[float, float], destination: Tuple[float, float], alternatives: int = 2) -> Dict[str, Any]:
    """
    Get main route + alternative routes from TomTom Routing API (alternatives param).
    Returns concise route summaries with geometry (for plotting).
    """
    if not TOMTOM_KEY:
        # fallback: return the main ETA via tomtom_client mock
        main = tomtom_client.get_route_eta(origin, destination)
        return {
            "origin": {"lat": round(origin[0], 6), "lon": round(origin[1], 6)},
            "destination": {"lat": round(destination[0], 6), "lon": round(destination[1], 6)},
            "routes": [{"distance_km": main["distance_km"], "eta_minutes": main["eta_minutes"], "traffic_delay_minutes": main.get("traffic_delay_minutes", 0), "geometry": []}],
        }

    # build loc string and call with alternatives parameter
    loc_str = f"{origin[0]},{origin[1]}:{destination[0]},{destination[1]}"
    url = f"{TOMTOM_BASE}/routing/1/calculateRoute/{loc_str}/json"
    params = {
        "key": TOMTOM_KEY,
        "routeType": "fastest",
        "traffic": "true",
        "maxAlternatives": alternatives  # CORRECTED PARAMETER NAME
    }

    try:
        r = requests.get(url, params=params, timeout=8)
        r.raise_for_status()
        data = r.json()
        routes = data.get("routes", [])
        summaries = []
        for rt in routes:
            summaries.append(_summarize_route_raw(rt))
        return {
            "origin": {"lat": round(origin[0], 6), "lon": round(origin[1], 6)},
            "destination": {"lat": round(destination[0], 6), "lon": round(destination[1], 6)},
            "routes": summaries,
            "fetched_at": int(time.time())
        }
    except Exception as e:
        # fallback to tomtom_client single-route
        main = tomtom_client.get_route_eta(origin, destination)
        return {"error": "tt_error", "message": str(e), "fallback": {"routes":[{"distance_km": main.get("distance_km"), "eta_minutes": main.get("eta_minutes"), "geometry": [] }] }}


def optimize_driver_route(stops: List[Tuple[float, float]]) -> Dict[str, Any]:
    """
    Optimize a multi-stop route. Returns optimized ordering (index list) and optional raw response.
    """
    return tomtom_client.optimize_waypoints(stops)


def get_route_matrix(origins: List[Tuple[float, float]], destinations: List[Tuple[float, float]]) -> Dict[str, Any]:
    """Return travel time matrix for given origins and destinations."""
    return tomtom_client.get_matrix_routes(origins, destinations)


def get_live_traffic_nearby(lat: float, lon: float, radius: int = 1000) -> Dict[str, Any]:
    """Return a small snapshot of live traffic around a point."""
    return tomtom_client.get_live_traffic(lat, lon, radius=radius)


def get_nearby_merchants_for_driver(lat: float, lon: float, query: str = "restaurant") -> Dict[str, Any]:
    """Find nearby merchants (helps suggest alternatives to customer/driver)."""
    return tomtom_client.search_nearby(lat, lon, query=query)


def exonerate_driver(order_id: str) -> Dict[str, Any]:
    """Mark a driver cleared from fault (used by agent after evidence analysis)."""
    return {
        "order_id": order_id,
        "driver_status": "cleared_of_fault",
        "timestamp": int(time.time())
    }


def get_driver_history(driver_id: str) -> Dict[str, Any]:
    """Return driver historical path (uses tomtom_client mock or real if available)."""
    return tomtom_client.get_driver_history(driver_id)