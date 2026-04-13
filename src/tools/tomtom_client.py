"""
src/tools/tomtom_client.py

Extended TomTom API Client Wrapper for Project Synapse (Prototype).
Supports Routing, Traffic, Search, Geocoding, Waypoint Optimization, Matrix Routing, etc.
"""

import time
import requests
from typing import Tuple, Dict, Any, List

import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

TOMTOM_KEY = os.environ.get("TOMTOM_API_KEY", "")
TOMTOM_BASE = "https://api.tomtom.com"

# If empty key, use mock mode (deterministic responses for demos)
USE_MOCK = not bool(TOMTOM_KEY.strip())


# ---------------------------
# Internal mock generators
# ---------------------------
def _mock_route(origin: Tuple[float, float], destination: Tuple[float, float]) -> Dict[str, Any]:
    (o_lat, o_lon), (d_lat, d_lon) = origin, destination
    dist_km = round(((o_lat - d_lat) ** 2 + (o_lon - d_lon) ** 2) ** 0.5 * 111, 2)
    eta_min = max(5, int(dist_km / 0.5))  # assume ~30km/h
    traffic_delay = int((o_lat * 100 + d_lat * 100) % 7)
    return {
        "distance_km": dist_km,
        "eta_minutes": eta_min + traffic_delay,
        "base_eta_minutes": eta_min,
        "traffic_delay_minutes": traffic_delay,
        "route_summary": f"{dist_km} km mock route",
        "fetched_at": int(time.time())
    }


# ---------------------------
# Public API Wrappers
# ---------------------------
def get_route_eta(origin: Tuple[float, float], destination: Tuple[float, float]) -> Dict[str, Any]:
    """Get ETA & distance using TomTom Routing API."""
    if USE_MOCK:
        return _mock_route(origin, destination)

    loc_str = f"{origin[0]},{origin[1]}:{destination[0]},{destination[1]}"
    url = f"{TOMTOM_BASE}/routing/1/calculateRoute/{loc_str}/json"
    params = {"key": TOMTOM_KEY, "traffic": "true", "routeType": "fastest"}

    try:
        r = requests.get(url, params=params, timeout=6)
        r.raise_for_status()
        data = r.json()
        summary = data.get("routes", [{}])[0].get("summary", {})
        distance_km = round(summary.get("lengthInMeters", 0) / 1000, 2)
        eta_min = int(summary.get("travelTimeInSeconds", 0) / 60)

        return {
            "distance_km": distance_km,
            "eta_minutes": eta_min,
            "base_eta_minutes": eta_min,
            "traffic_delay_minutes": summary.get("trafficDelayInSeconds", 0) // 60,
            "route_summary": summary,
            "fetched_at": int(time.time()),
            "raw": data
        }
    except Exception as e:
        return {"error": "routing_failed", "message": str(e), "fallback": _mock_route(origin, destination)}


def get_traffic_delay(origin: Tuple[float, float], destination: Tuple[float, float]) -> Dict[str, Any]:
    """Get traffic delay estimate."""
    if USE_MOCK:
        return {"traffic_delay_minutes": _mock_route(origin, destination)["traffic_delay_minutes"]}

    route = get_route_eta(origin, destination)
    if "error" in route:
        return {"error": "traffic_failed", "message": route.get("message"), "traffic_delay_minutes": 0}
    return {"traffic_delay_minutes": route.get("traffic_delay_minutes", 0)}


def search_nearby(lat: float, lon: float, query: str = "restaurant", radius: int = 1000) -> Dict[str, Any]:
    """Search nearby POIs using TomTom Search API."""
    if USE_MOCK:
        return {
            "results": [
                {"merchant_id": "mock1", "name": f"{query} Express", "lat": lat + 0.001, "lon": lon + 0.001, "est_prep_min": 15},
                {"merchant_id": "mock2", "name": f"Fast {query}", "lat": lat - 0.001, "lon": lon - 0.001, "est_prep_min": 20},
                {"merchant_id": "mock3", "name": f"Quick {query}", "lat": lat + 0.0005, "lon": lon - 0.0005, "est_prep_min": 18},
            ],
            "fetched_at": int(time.time()),
            "mock": True
        }

    url = f"{TOMTOM_BASE}/search/2/search/{requests.utils.requote_uri(query)}.json"
    params = {"key": TOMTOM_KEY, "lat": lat, "lon": lon, "radius": radius}

    try:
        r = requests.get(url, params=params, timeout=6)
        r.raise_for_status()
        data = r.json()
        results = []
        for res in data.get("results", [])[:5]:
            pos = res.get("position", {})
            name = res.get("poi", {}).get("name") or res.get("address", {}).get("freeformAddress")
            results.append({
                "merchant_id": res.get("id", ""),
                "name": name,
                "lat": pos.get("lat"),
                "lon": pos.get("lon"),
                "est_prep_min": 20  # default assumption
            })
        return {"results": results, "fetched_at": int(time.time()), "raw": data}
    except Exception as e:
        return {"error": "search_failed", "message": str(e), "results": []}


# ---------------------------
# Extra Features
# ---------------------------
def optimize_waypoints(locations: List[Tuple[float, float]]) -> Dict[str, Any]:
    """Optimize sequence of waypoints (multi-stop deliveries)."""
    if USE_MOCK:
        return {"optimized_order": list(range(len(locations))), "mock": True}

    url = f"{TOMTOM_BASE}/routing/1/matrix/json"
    body = {"origins": [{"point": {"latitude": lat, "longitude": lon}} for lat, lon in locations],
            "destinations": [{"point": {"latitude": lat, "longitude": lon}} for lat, lon in locations]}
    params = {"key": TOMTOM_KEY}

    try:
        r = requests.post(url, params=params, json=body, timeout=8)
        r.raise_for_status()
        data = r.json()
        # For simplicity, return identity order
        return {"optimized_order": list(range(len(locations))), "raw": data}
    except Exception as e:
        return {"error": "waypoint_failed", "message": str(e), "optimized_order": list(range(len(locations)))}


def get_matrix_routes(origins: List[Tuple[float, float]], destinations: List[Tuple[float, float]]) -> Dict[str, Any]:
    """Get travel matrix between multiple origins and destinations."""
    if USE_MOCK:
        return {"matrix": [[5 for _ in destinations] for _ in origins], "mock": True}

    url = f"{TOMTOM_BASE}/routing/1/matrix/json"
    body = {
        "origins": [{"point": {"latitude": lat, "longitude": lon}} for lat, lon in origins],
        "destinations": [{"point": {"latitude": lat, "longitude": lon}} for lat, lon in destinations],
    }
    params = {"key": TOMTOM_KEY}

    try:
        r = requests.post(url, params=params, json=body, timeout=8)
        r.raise_for_status()
        return {"matrix": r.json()}
    except Exception as e:
        return {"error": "matrix_failed", "message": str(e)}


def geocode_address(address: str) -> Dict[str, Any]:
    """Convert address string to coordinates."""
    if USE_MOCK:
        return {"lat": 1.29027, "lon": 103.851959, "mock": True}

    url = f"{TOMTOM_BASE}/search/2/geocode/{requests.utils.requote_uri(address)}.json"
    params = {"key": TOMTOM_KEY}

    try:
        r = requests.get(url, params=params, timeout=6)
        r.raise_for_status()
        data = r.json()
        pos = data.get("results", [{}])[0].get("position", {})
        return {"lat": pos.get("lat"), "lon": pos.get("lon"), "raw": data}
    except Exception as e:
        return {"error": "geocode_failed", "message": str(e)}


def reverse_geocode(lat: float, lon: float) -> Dict[str, Any]:
    """Convert coordinates to address string."""
    if USE_MOCK:
        return {"address": "Mock Street 123, Singapore", "mock": True}

    url = f"{TOMTOM_BASE}/search/2/reverseGeocode/{lat},{lon}.json"
    params = {"key": TOMTOM_KEY}

    try:
        r = requests.get(url, params=params, timeout=6)
        r.raise_for_status()
        data = r.json()
        return {"address": data.get("addresses", [{}])[0].get("address", {}), "raw": data}
    except Exception as e:
        return {"error": "reverse_geocode_failed", "message": str(e)}


def get_live_traffic(lat: float, lon: float, radius: int = 1000) -> Dict[str, Any]:
    """Get live traffic flow data."""
    if USE_MOCK:
        return {"speed": 30, "free_flow_speed": 40, "congestion": "low", "mock": True}

    url = f"{TOMTOM_BASE}/traffic/services/4/flowSegmentData/absolute/10/json"
    params = {"key": TOMTOM_KEY, "point": f"{lat},{lon}"}

    try:
        r = requests.get(url, params=params, timeout=6)
        r.raise_for_status()
        return {"traffic": r.json()}
    except Exception as e:
        return {"error": "traffic_flow_failed", "message": str(e)}


def check_geofence(lat: float, lon: float, fence_id: str) -> Dict[str, Any]:
    """Check if a location is inside a geofence region (mock for now)."""
    if USE_MOCK:
        return {"inside": bool(int(lat * 1000) % 2), "fence_id": fence_id, "mock": True}

    # Real geofencing API requires prior setup of fences in TomTom console
    return {"inside": False, "fence_id": fence_id, "note": "Real geofence requires TomTom setup"}


def get_driver_history(driver_id: str) -> Dict[str, Any]:
    """Return driver’s historical path (mock)."""
    if USE_MOCK:
        return {
            "driver_id": driver_id,
            "history": [
                {"lat": 1.29027, "lon": 103.851959, "ts": int(time.time()) - 300},
                {"lat": 1.29127, "lon": 103.852959, "ts": int(time.time()) - 200},
                {"lat": 1.29227, "lon": 103.853959, "ts": int(time.time()) - 100},
            ],
            "mock": True
        }
    return {"driver_id": driver_id, "history": [], "note": "Real location history requires TomTom account setup"}
