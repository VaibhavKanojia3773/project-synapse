"""
GrabExpress tools for "Recipient Unavailable" scenario.
Mirrors existing tool style. Uses tomtom_client for POI search.
"""
import time, random
from typing import Dict, Any, List, Optional
from src.tools.tomtom_client import search_nearby

def contact_recipient_via_chat(order_id: str) -> Dict[str, Any]:
    canned = [
        {"response": "Leave with concierge", "permission": True},
        {"response": "Leave with neighbor", "permission": True},
        {"response": "Deliver tomorrow", "permission": False},
        {"response": "No response", "permission": False},
    ]
    choice = random.choice(canned)
    return {
        "order_id": order_id,
        "action": "contact_recipient_via_chat",
        "recipient_response": choice["response"],
        "permission": choice["permission"],
        "timestamp": int(time.time())
    }

def suggest_safe_drop_off(order_id: str, recipient_response: str) -> Dict[str, Any]:
    candidates = ["Building concierge", "Security desk", "Trusted neighbor (same floor)"]
    if "concierge" in recipient_response.lower():
        suggested = "Building concierge"
    elif "neighbor" in recipient_response.lower():
        suggested = "Trusted neighbor (same floor)"
    else:
        suggested = random.choice(candidates)
    return {
        "order_id": order_id,
        "action": "suggest_safe_drop_off",
        "suggested_location": suggested,
        "notes": f"Based on recipient hint: {recipient_response}",
        "timestamp": int(time.time())
    }

def find_nearby_locker(lat: float, lon: float, limit: int = 3) -> Dict[str, Any]:
    res = search_nearby(lat, lon, query="parcel locker")
    lockers: List[Dict[str, Any]] = []
    for r in res.get("results", [])[:max(1, limit)]:
        lockers.append({
            "locker_id": r.get("id") or r.get("poi", {}).get("id") or f"locker_{len(lockers)+1}",
            "name": r.get("name") or r.get("poi", {}).get("name", "Parcel Locker"),
            "lat": r.get("lat") or r.get("position", {}).get("lat"),
            "lon": r.get("lon") or r.get("position", {}).get("lon"),
            "distance_m": r.get("dist") or r.get("distance") or None
        })
    return {"action": "find_nearby_locker", "results": lockers, "fetched_at": res.get("fetched_at", int(time.time()))}

def notify_resolution(order_id: str, resolution: Dict[str, Any]) -> Dict[str, Any]:
    status = resolution.get("status")
    if status == "delivered_to_safe_location":
        msg = f"Delivered safely to: {resolution.get('location')}."
    elif status == "redirected_to_locker":
        loc = resolution.get("locker", {}).get("name", "nearest parcel locker")
        msg = f"Redirected to secure locker: {loc}."
    else:
        msg = "No safe fallback available. Escalating to support."
    return {"order_id": order_id, "message": msg, "status": status, "timestamp": int(time.time())}

def handle_recipient_unavailable(order_id: str, lat: float, lon: float) -> Dict[str, Any]:
    trace: List[Dict[str, Any]] = []
    contact = contact_recipient_via_chat(order_id); trace.append(contact)
    if contact["permission"]:
        safe = suggest_safe_drop_off(order_id, contact["recipient_response"]); trace.append(safe)
        final = {"status": "delivered_to_safe_location", "location": safe["suggested_location"]}
    else:
        lockers = find_nearby_locker(lat, lon, limit=3); trace.append(lockers)
        if lockers.get("results"):
            final = {"status": "redirected_to_locker", "locker": lockers["results"][0]}
        else:
            final = {"status": "failed_no_alternative", "message": "No safe drop-off or lockers found"}
    note = notify_resolution(order_id, final); trace.append({"action": "notify_resolution", **note})
    return {"order_id": order_id, "resolution": final, "trace": trace, "timestamp": int(time.time())}
