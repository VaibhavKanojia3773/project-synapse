"""
src/tools/customer_tools.py

Customer-facing tools for Project Synapse.
Handles notifications, alternative suggestions, vouchers, and resolution updates.
"""

import time
import random
from typing import Dict, Any, List, Optional


# ---------------------------
# Internal helpers
# ---------------------------
def _generate_voucher(discount: int = 10, expiry_minutes: int = 60) -> Dict[str, Any]:
    """Simulate voucher creation with discount & expiry."""
    voucher_code = f"VOUCHER{random.randint(1000, 9999)}"
    expiry_time = int(time.time()) + expiry_minutes * 60
    return {
        "code": voucher_code,
        "discount_percent": discount,
        "expiry": expiry_time
    }


# ---------------------------
# Public Tools
# ---------------------------
def notify_customer(order_id: str, message: str, voucher: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Notify customer about delays, updates, or offers.
    Can include voucher details.
    """
    return {
        "order_id": order_id,
        "notification": message,
        "voucher": voucher,
        "timestamp": int(time.time())
    }


def suggest_alternative(order_id: str, merchants: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Suggest alternative merchants to customer if primary is delayed/unavailable.
    merchants: list of dicts [{merchant_id, name, prep_time_min, is_overloaded}]
    """
    suggestions = [
        {
            "merchant_id": m["merchant_id"],
            "name": m["name"],
            "prep_time_min": m["prep_time_min"],
            "is_overloaded": m["is_overloaded"]
        }
        for m in merchants[:3]  # top 3 suggestions
    ]
    return {
        "order_id": order_id,
        "alternative_suggestions": suggestions,
        "timestamp": int(time.time())
    }


def notify_resolution(order_id: str, resolution_message: str) -> Dict[str, Any]:
    """
    Communicate final resolution to customer after disputes.
    """
    return {
        "order_id": order_id,
        "resolution": resolution_message,
        "timestamp": int(time.time())
    }


def offer_voucher(order_id: str, discount: int = 10, expiry_minutes: int = 60) -> Dict[str, Any]:
    """
    Generate and notify customer with a voucher.
    """
    voucher = _generate_voucher(discount=discount, expiry_minutes=expiry_minutes)
    return notify_customer(
        order_id,
        message=f"As an apology, here’s a {discount}% off voucher valid for {expiry_minutes} minutes.",
        voucher=voucher
    )
