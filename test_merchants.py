from src.tools import merchant_tools as mt

print("=== MERCHANT STATUS TEST ===")
print(mt.get_merchant_status("merchant_123"))

print("\n=== NEARBY MERCHANTS TEST ===")
print(mt.get_nearby_merchants(1.290270, 103.851959))

print("\n=== DISPUTE SIMULATION ===")
flow = mt.initiate_mediation_flow("order_001")
print(flow)
driver_ev = mt.collect_evidence("driver")
customer_ev = mt.collect_evidence("customer")
analysis = mt.analyze_evidence(driver_ev, customer_ev)
print(analysis)
print(mt.notify_resolution("order_001", analysis))
