"""
test_customer.py
Quick tests for customer tools.
"""

from src.tools.customer_tools import notify_customer, suggest_alternative, notify_resolution, offer_voucher

# === Notify Customer Test ===
print("=== NOTIFY CUSTOMER TEST ===")
print(notify_customer("order_001", "Your order is delayed by 15 minutes."))

# === Suggest Alternative Test ===
print("\n=== SUGGEST ALTERNATIVE TEST ===")
fake_merchants = [
    {"merchant_id": "m1", "name": "Pizza Palace", "prep_time_min": 20, "is_overloaded": False},
    {"merchant_id": "m2", "name": "Burger Barn", "prep_time_min": 15, "is_overloaded": False},
    {"merchant_id": "m3", "name": "Sushi Spot", "prep_time_min": 40, "is_overloaded": True},
    {"merchant_id": "m4", "name": "Taco Town", "prep_time_min": 18, "is_overloaded": False},
]
print(suggest_alternative("order_002", fake_merchants))

# === Notify Resolution Test ===
print("\n=== NOTIFY RESOLUTION TEST ===")
print(notify_resolution("order_003", "Refund issued. Driver cleared of fault."))

# === Offer Voucher Test ===
print("\n=== OFFER VOUCHER TEST ===")
print(offer_voucher("order_004", discount=15, expiry_minutes=120))
