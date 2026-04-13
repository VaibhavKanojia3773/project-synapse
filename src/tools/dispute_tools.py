"""
src/tools/dispute_tools.py

Dispute resolution and evidence management tools for Project Synapse.
Handles mediation, evidence collection, analysis, and automated resolution.
"""
import time
import random
from typing import Dict, Any, List


# ---------------------------
# Public Tools
# ---------------------------
def initiate_mediation_flow(order_id: str) -> Dict[str, Any]:
    """Start a dispute mediation flow for an order."""
    return {
        "order_id": order_id,
        "status": "mediation_initiated",
        "actions": ["collect_evidence_driver", "collect_evidence_customer"],
        "timestamp": int(time.time())
    }


def collect_evidence(order_id: str, party: str, evidence_type: str = "photo", evidence_data: str = None) -> Dict[str, Any]:
    """
    Collect evidence from driver or customer.
    For prototype: simulate with photo/questionnaire metadata.
    """
    evidence_id = f"{party}_{random.randint(1000,9999)}"
    return {
        "order_id": order_id,
        "party": party,
        "evidence_id": evidence_id,
        "evidence_type": evidence_type,
        "content": f"Sample {evidence_type} evidence from {party}",
        "evidence_data": evidence_data,
        "timestamp": int(time.time())
    }


def analyze_evidence(order_id: str, evidences: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Analyze collected evidence and return fault attribution.
    For now: mock logic to alternate between merchant/driver fault.
    """
    fault = random.choice(["merchant", "driver", "unclear"])
    resolution = []

    if fault == "merchant":
        resolution = ["issue_instant_refund", "log_merchant_packaging_feedback"]
    elif fault == "driver":
        resolution = ["issue_instant_refund", "penalize_driver"]
    else:
        resolution = ["issue_partial_refund"]

    return {
        "order_id": order_id,
        "fault": fault,
        "resolution": resolution,
        "timestamp": int(time.time())
    }


def issue_instant_refund(order_id: str, amount: float = 5.0) -> Dict[str, Any]:
    """Refund customer instantly."""
    return {
        "order_id": order_id,
        "action": "instant_refund",
        "amount": amount,
        "timestamp": int(time.time())
    }


def penalize_driver(driver_id: str, penalty: float = 2.0) -> Dict[str, Any]:
    """Apply penalty to driver for dispute fault."""
    return {
        "driver_id": driver_id,
        "action": "penalized",
        "penalty_amount": penalty,
        "timestamp": int(time.time())
    }


def exonerate_driver(driver_id: str) -> Dict[str, Any]:
    """Clear driver of fault in dispute."""
    return {
        "driver_id": driver_id,
        "action": "cleared_of_fault",
        "timestamp": int(time.time())
    }


def log_merchant_packaging_feedback(merchant_id: str, feedback: str) -> Dict[str, Any]:
    """Send structured feedback to merchant."""
    return {
        "merchant_id": merchant_id,
        "feedback": feedback,
        "action": "feedback_logged",
        "timestamp": int(time.time())
    }


def close_resolution(order_id: str, final_message: str) -> Dict[str, Any]:
    """Close dispute with final communication to customer and driver."""
    return {
        "order_id": order_id,
        "status": "resolution_closed",
        "message": final_message,
        "timestamp": int(time.time())
    }