from pprint import pprint
from src.tools.tomtom_client import get_route_eta, search_nearby, get_traffic_delay

origin = (1.290270, 103.851959)     # Raffles Place
destination = (1.2833, 103.8603)   # Marina Bay Sands

print("=== ROUTE TEST ===")
route = get_route_eta(origin, destination)
print(f"Distance: {route.get('distance_km')} km")
print(f"ETA: {route.get('eta_minutes')} minutes")
print(f"Traffic Delay: {route.get('traffic_delay_minutes')} minutes")

print("\n=== TRAFFIC DELAY TEST ===")
traffic = get_traffic_delay(origin, destination)
print(f"Traffic Delay: {traffic.get('traffic_delay_minutes')} minutes")

print("\n=== SEARCH NEARBY TEST ===")
search_results = search_nearby(1.290270, 103.851959, query="restaurant")
for r in search_results.get("results", []):
    print(f"- {r['name']} (est prep {r['est_prep_min']} min)")
