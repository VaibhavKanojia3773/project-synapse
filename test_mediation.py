"""
test_mediation.py
Quick simulation of mediation workflow for Project Synapse.
"""

from src.tools import mediation_tools as mt

if __name__ == "__main__":
    order_id = "order_999"

    print("=== INITIATE MEDIATION ===")
    print(mt.initiate_mediation_flow(order_id))

    print("\n=== COLLECT EVIDENCE ===")
    ev1 = mt.collect_evidence(order_id, "driver", "photo", "driver_photo.jpg")
    ev2 = mt.collect_evidence(order_id, "customer", "photo", "customer_photo.jpg")
    print(ev1)
    print(ev2)

    print("\n=== ANALYZE EVIDENCE ===")
    print(mt.analyze_evidence(order_id, [ev1, ev2]))
