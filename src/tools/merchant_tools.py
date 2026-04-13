"""
src/tools/merchant_tools.py

Merchant-related tools for GrabFood & GrabMart scenarios.
Handles merchant availability, prep-time checks, and nearby alternative lookup.

NOTE: Mediation / evidence tools live in mediation_tools.py and dispute_tools.py.
"""

import random
import time
from typing import Dict, Any

from src.tools.tomtom_client import search_nearby


def get_merchant_status(merchant_id: str) -> Dict[str, Any]:
    """Check a merchant's current status including prep time and overload flag."""
    # Seed by merchant_id so the same merchant gives consistent results within a demo
    seed = sum(ord(c) for c in merchant_id)
    rng = random.Random(seed)

    prep_time = rng.choice([15, 20, 25, 30, 40, 45])
    is_open = rng.random() > 0.2  # 80% chance open

    return {
        "merchant_id": merchant_id,
        "status": "open" if is_open else "closed",
        "prep_time_min": prep_time if is_open else None,
        "is_overloaded": prep_time > 30,
        "timestamp": int(time.time()),
    }


def get_nearby_merchants(lat: float, lon: float, query: str = "restaurant") -> Dict[str, Any]:
    """Find nearby alternative merchants with simulated prep times."""
    results = search_nearby(lat, lon, query=query)
    enriched = []
    for i, r in enumerate(results.get("results", [])):
        rng = random.Random(int(lat * 1000) + i)
        prep_time = rng.randint(10, 45)
        enriched.append({
            "merchant_id": r.get("merchant_id"),
            "name": r.get("name"),
            "lat": r.get("lat"),
            "lon": r.get("lon"),
            "prep_time_min": prep_time,
            "is_overloaded": prep_time > 30,
        })
    return {"results": enriched, "fetched_at": results.get("fetched_at", int(time.time()))}
