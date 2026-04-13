"""
Quick tests for GrabExpress "Recipient Unavailable" flow.
"""
from pprint import pprint
from src.tools.express_tools import (
    contact_recipient_via_chat,
    suggest_safe_drop_off,
    find_nearby_locker,
    handle_recipient_unavailable,
)

ORDER_ID = "ORD_EXP_001"
LAT, LON = 1.29027, 103.851959

print("=== CONTACT RECIPIENT TEST ===")
contact = contact_recipient_via_chat(ORDER_ID)
pprint(contact)

if contact["permission"]:
    print("\n=== SAFE DROP-OFF SUGGESTION ===")
    safe = suggest_safe_drop_off(ORDER_ID, contact["recipient_response"])
    pprint(safe)
else:
    print("\n=== FIND NEARBY LOCKER ===")
    lockers = find_nearby_locker(LAT, LON)
    pprint(lockers)

print("\n=== FULL ORCHESTRATION (handle_recipient_unavailable) ===")
full = handle_recipient_unavailable(ORDER_ID, LAT, LON)
pprint(full)
