"""
test_dispute.py
Quick tests for dispute resolution tools.
"""

from src.tools.dispute_tools import (
    initiate_mediation_flow,
    collect_evidence,
    analyze_evidence,
    issue_instant_refund,
    penalize_driver,
    exonerate_driver,
    log_merchant_packaging_feedback,
    close_resolution
)

# === INITIATE MEDIATION ===
print("=== INITIATE MEDIATION TEST ===")
print(initiate_mediation_flow("order_101"))

# === COLLECT EVIDENCE ===
print("\n=== COLLECT EVIDENCE TEST ===")
ev1 = collect_evidence("order_101", "driver", "photo")
ev2 = collect_evidence("order_101", "customer", "photo")
print(ev1)
print(ev2)

# === ANALYZE EVIDENCE ===
print("\n=== ANALYZE EVIDENCE TEST ===")
analysis = analyze_evidence("order_101", [ev1, ev2])
print(analysis)

# === RESOLUTION ACTIONS ===
print("\n=== RESOLUTION ACTIONS TEST ===")
if "issue_instant_refund" in analysis["resolution"]:
    print(issue_instant_refund("order_101", amount=6.5))

if "penalize_driver" in analysis["resolution"]:
    print(penalize_driver("driver_007", penalty=3.0))

if "log_merchant_packaging_feedback" in analysis["resolution"]:
    print(log_merchant_packaging_feedback("merchant_456", "Seal broken, weak packaging."))

# === CLOSE RESOLUTION ===
print("\n=== CLOSE RESOLUTION TEST ===")
print(close_resolution("order_101", "Resolution complete. Customer refunded. Driver cleared."))
