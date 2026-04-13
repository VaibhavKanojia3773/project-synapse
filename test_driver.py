"""
test_driver.py
Quick tests for driver_tools with compact, human-friendly output.
"""

from src.tools.driver_tools import (
    reroute_driver,
    assign_driver_task,
    calculate_alternative_route,
    exonerate_driver,
)

# Dummy coordinates near Singapore
current_location = (1.29027, 103.851959)  # HQ
destination = (1.28339, 103.86022)        # Nearby dropoff


print("=== DRIVER REROUTE TEST ===")
reroute = reroute_driver("driver_123", destination, current_location)
print(f"Driver {reroute['driver_id']} {reroute['action']} → {reroute['distance_km']} km, ETA {reroute['eta_minutes']} min")


print("\n=== DRIVER TASK ASSIGNMENT TEST ===")
task = assign_driver_task("driver_123", "Deliver short GrabMart order nearby")
print(f"Task assigned to {task['driver_id']}: {task['task']} ({task['status']})")


print("\n=== ALTERNATIVE ROUTE TEST ===")
alt_route = calculate_alternative_route(current_location, destination)
print(f"Alt Route: {alt_route['summary']}")
print("Key Points:")
for p in alt_route["key_points"]:
    print(f" - {p['label']}: ({p['lat']}, {p['lon']})")


print("\n=== EXONERATE DRIVER TEST ===")
exoneration = exonerate_driver("order_001")
print(f"Order {exoneration['order_id']}: Driver {exoneration['driver_status']}")
