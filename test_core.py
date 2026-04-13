"""
test_core.py — End-to-end test harness for the Synapse agent.

Runs two scenarios (overloaded restaurant, packaging dispute) and
pretty-prints the full agent trace.
"""

import json
from src.agent.agent_core import Agent, AGENT_LOG_STORE

# ── Tool imports (with fallback mocks) ────────────────────────────────────

def _make_mock(name):
    def _fn(*args, **kwargs):
        return {"mock": True, "tool": name, "args": kwargs}
    _fn.__name__ = name
    _fn.__doc__ = f"Mock for {name}"
    return _fn

try:
    from src.tools.driver_tools import (
        reroute_driver, assign_driver_task,
        calculate_alternative_routes, exonerate_driver,
    )
except ImportError as e:
    print(f"[WARN] driver_tools import failed: {e}")
    reroute_driver = _make_mock("reroute_driver")
    assign_driver_task = _make_mock("assign_driver_task")
    calculate_alternative_routes = _make_mock("calculate_alternative_routes")
    exonerate_driver = _make_mock("exonerate_driver")

try:
    from src.tools.merchant_tools import get_merchant_status, get_nearby_merchants
except ImportError as e:
    print(f"[WARN] merchant_tools import failed: {e}")
    get_merchant_status = _make_mock("get_merchant_status")
    get_nearby_merchants = _make_mock("get_nearby_merchants")

try:
    from src.tools.customer_tools import notify_customer, suggest_alternative, notify_resolution, offer_voucher
except ImportError as e:
    print(f"[WARN] customer_tools import failed: {e}")
    notify_customer = _make_mock("notify_customer")
    suggest_alternative = _make_mock("suggest_alternative")
    notify_resolution = _make_mock("notify_resolution")
    offer_voucher = _make_mock("offer_voucher")

try:
    from src.tools.mediation_tools import initiate_mediation_flow, collect_evidence, analyze_evidence
except ImportError as e:
    print(f"[WARN] mediation_tools import failed: {e}")
    initiate_mediation_flow = _make_mock("initiate_mediation_flow")
    collect_evidence = _make_mock("collect_evidence")
    analyze_evidence = _make_mock("analyze_evidence")

try:
    from src.tools.dispute_tools import issue_instant_refund, penalize_driver, log_merchant_packaging_feedback
except ImportError as e:
    print(f"[WARN] dispute_tools import failed: {e}")
    issue_instant_refund = _make_mock("issue_instant_refund")
    penalize_driver = _make_mock("penalize_driver")
    log_merchant_packaging_feedback = _make_mock("log_merchant_packaging_feedback")

try:
    from src.tools.tomtom_client import get_route_eta, get_traffic_delay, search_nearby
except ImportError as e:
    print(f"[WARN] tomtom_client import failed: {e}")
    get_route_eta = _make_mock("get_route_eta")
    get_traffic_delay = _make_mock("get_traffic_delay")
    search_nearby = _make_mock("search_nearby")

# ── Build agent ───────────────────────────────────────────────────────────

agent = Agent()

for name, fn in {
    "get_merchant_status": get_merchant_status,
    "get_nearby_merchants": get_nearby_merchants,
    "notify_customer": notify_customer,
    "suggest_alternative": suggest_alternative,
    "notify_resolution": notify_resolution,
    "offer_voucher": offer_voucher,
    "reroute_driver": reroute_driver,
    "assign_driver_task": assign_driver_task,
    "calculate_alternative_routes": calculate_alternative_routes,
    "exonerate_driver": exonerate_driver,
    "initiate_mediation_flow": initiate_mediation_flow,
    "collect_evidence": collect_evidence,
    "analyze_evidence": analyze_evidence,
    "issue_instant_refund": issue_instant_refund,
    "penalize_driver": penalize_driver,
    "log_merchant_packaging_feedback": log_merchant_packaging_feedback,
    "get_route_eta": get_route_eta,
    "get_traffic_delay": get_traffic_delay,
    "search_nearby": search_nearby,
}.items():
    agent.register_tool(name, fn)

# ── Scenarios ─────────────────────────────────────────────────────────────

SCENARIO_OVERLOADED = """
Order order_001: Customer ordered from Merchant merchant_abc (GrabFood).
Merchant reports prep_time = 40 minutes (overloaded).
Driver driver_456 is at merchant location, customer is worried about delay.
Please propose an action plan to minimize customer wait, reduce driver idle
time, and provide transparent communication.
"""

SCENARIO_DISPUTE = """
Order order_002: On delivery, customer reports spilled drink and damaged
packaging. Driver says package was sealed when picked up. Need to collect
evidence from both parties, analyze and resolve quickly.
"""


def pretty_print_run(result):
    if "error" in result:
        print(f"  ERROR: {result['error']}")
        print(f"  Raw:   {result.get('raw', '')[:300]}")
        return

    plan = result.get("llm_plan", {})
    print("\n  THOUGHTS:")
    for i, t in enumerate(plan.get("thoughts", []), 1):
        print(f"    {i}. {t}")

    print("\n  EXECUTION TRACE:")
    for entry in result.get("trace", []):
        role = entry.get("role")
        if role == "action_start":
            print(f"    > CALL: {entry.get('tool')}({entry.get('args', {})})")
        elif role == "action_done":
            print(f"    < DONE: {entry.get('tool')} -> {entry.get('summary', {})}")
        elif role == "action_error":
            print(f"    ! ERR:  {entry}")

    print("\n  FINAL DECISION:")
    fd = result.get("final_decision", {})
    print(f"    Plan: {fd.get('final_plan', 'N/A')}")
    if fd.get("closing_actions"):
        for ca in fd["closing_actions"]:
            print(f"    Closing: {ca.get('tool')}({ca.get('args', {})})")

    print(f"\n  Run ID: {result.get('run_id')}")
    print(f"  Actions executed: {len(result.get('actions_executed', []))}")


if __name__ == "__main__":
    print("=" * 60)
    print("Scenario 1: Overloaded Restaurant")
    print("=" * 60)
    pretty_print_run(agent.run(SCENARIO_OVERLOADED))

    print("\n" + "=" * 60)
    print("Scenario 2: Packaging / Spill Dispute")
    print("=" * 60)
    pretty_print_run(agent.run(SCENARIO_DISPUTE))

    print(f"\nTotal actions logged: {AGENT_LOG_STORE['total_actions']}")
    print(f"Total runs: {len(AGENT_LOG_STORE['runs'])}")
