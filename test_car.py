"""
Quick tests for GrabCar "Sudden Major Traffic Obstruction" flow.
"""
from pprint import pprint
from src.tools.car_tools import (
    check_traffic,
    calculate_alternative_route,
    notify_passenger_and_driver,
    handle_major_traffic_obstruction,
)

ORIGIN = (28.667910, 77.233029)
DEST = (28.661984, 77.240025)

print("=== CHECK TRAFFIC ===")
traffic = check_traffic(ORIGIN, DEST)
pprint(traffic)

print("\n=== CALCULATE ALTERNATIVE ROUTE ===")
alt = calculate_alternative_route(ORIGIN, DEST)
pprint(alt)

print("\n=== NOTIFY PASSENGER & DRIVER ===")
note = notify_passenger_and_driver(alt)
pprint(note)

print("\n=== FULL ORCHESTRATION (handle_major_traffic_obstruction) ===")
res = handle_major_traffic_obstruction(ORIGIN, DEST)
pprint(res)
