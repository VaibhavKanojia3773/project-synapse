# src/tools/mediation_tools.py
"""
Mediation and evidence-analysis tools for handling customer-driver disputes
(e.g., damaged packaging, spilled items).

Provides the full evidence lifecycle:
  initiate_mediation_flow  -> open a case
  collect_evidence         -> attach evidence from a party
  analyze_evidence         -> determine fault from collected evidence
"""

import time
from typing import Dict, Any, List, Optional


def initiate_mediation_flow(order_id: str) -> Dict[str, Any]:
    """Open a mediation case for a disputed order."""
    return {
        "order_id": order_id,
        "status": "mediation_initiated",
        "actions": ["collect_evidence_driver", "collect_evidence_customer"],
        "timestamp": int(time.time()),
    }


def collect_evidence(
    order_id: str,
    party: str,
    evidence_type: str = "photo",
    evidence_data: Optional[str] = None,
) -> Dict[str, Any]:
    """Collect evidence from a party (driver or customer).

    Args:
        order_id:      The disputed order.
        party:         'driver' or 'customer'.
        evidence_type: 'photo', 'text', etc.
        evidence_data: Path or identifier for the uploaded evidence.
    """
    return {
        "order_id": order_id,
        "party": party,
        "evidence_type": evidence_type,
        "evidence_data": evidence_data or f"mock_{party}_{evidence_type}.jpg",
        "status": "evidence_collected",
        "timestamp": int(time.time()),
    }


def analyze_evidence(order_id: str, evidences: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    """Analyze collected evidence and attribute fault.

    Uses keyword heuristics on evidence filenames/data to simulate a realistic
    analysis engine:
      - Customer reports damage + driver says sealed -> merchant fault
      - Customer reports damage + no driver proof   -> driver fault
      - Otherwise                                    -> escalate
    """
    evidences = evidences or []
    order_evidences = [ev for ev in evidences if ev.get("order_id") == order_id]

    if not order_evidences:
        return {
            "order_id": order_id,
            "summary": "No evidence found for this order to analyze.",
            "fault": "unclear",
            "resolution": ["escalate_to_support"],
            "timestamp": int(time.time()),
        }

    customer_has_complaint = False
    driver_claims_ok = False

    damage_keywords = ("spill", "damage", "broken", "leaking", "crushed", "tampered")
    intact_keywords = ("sealed", "intact", "good_condition", "no_damage", "ok")

    for ev in order_evidences:
        data = (ev.get("evidence_data") or "").lower()
        party = ev.get("party", "")
        if party == "customer" and any(k in data for k in damage_keywords):
            customer_has_complaint = True
        if party == "driver" and any(k in data for k in intact_keywords):
            driver_claims_ok = True

    # Decision logic
    if customer_has_complaint and driver_claims_ok:
        fault = "merchant"
        summary = (
            "Customer reported damage, but driver evidence shows the package was "
            "sealed on pickup. Issue likely originated from merchant packaging."
        )
    elif customer_has_complaint and not driver_claims_ok:
        fault = "driver"
        summary = (
            "Customer reported damage and there is no evidence the package was "
            "secure during transit. Fault attributed to the driver."
        )
    else:
        fault = "unclear"
        summary = "The evidence provided was inconclusive."

    resolution_map = {
        "driver": ["issue_instant_refund", "penalize_driver"],
        "merchant": ["issue_instant_refund", "exonerate_driver", "log_merchant_packaging_feedback"],
        "unclear": ["issue_partial_refund", "escalate_to_support"],
    }

    return {
        "order_id": order_id,
        "summary": summary,
        "fault": fault,
        "resolution": resolution_map[fault],
        "evidence_reviewed": [e.get("evidence_data") for e in order_evidences],
        "timestamp": int(time.time()),
    }
