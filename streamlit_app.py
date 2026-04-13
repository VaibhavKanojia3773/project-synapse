# streamlit_app.py
"""
Project Synapse — Streamlit UI
Single-file web application for the Agentic Last-Mile Coordinator demo.

Run with:  streamlit run streamlit_app.py
"""

import os
import json
import tempfile
import streamlit as st
import folium
from streamlit_folium import st_folium
from typing import Any

# ── Project imports ──────────────────────────────────────────────────────────
from src.agent.agent_core import Agent
from src.tools.tomtom_client import get_route_eta, search_nearby, get_traffic_delay
from src.tools.driver_tools import (
    reroute_driver, assign_driver_task,
    calculate_alternative_routes, exonerate_driver,
)
from src.tools.merchant_tools import get_merchant_status, get_nearby_merchants
from src.tools.customer_tools import (
    notify_customer, suggest_alternative, notify_resolution, offer_voucher,
)
from src.tools.mediation_tools import (
    initiate_mediation_flow, collect_evidence, analyze_evidence,
)
from src.tools.dispute_tools import (
    issue_instant_refund, penalize_driver,
    log_merchant_packaging_feedback, close_resolution,
    exonerate_driver as dispute_exonerate,
)
from src.tools.express_tools import handle_recipient_unavailable
from src.tools.car_tools import handle_major_traffic_obstruction


# ── Helpers ──────────────────────────────────────────────────────────────────

def pretty_json(obj: Any) -> str:
    try:
        return json.dumps(obj, indent=2, default=str)
    except Exception:
        return str(obj)


def build_agent() -> Agent:
    """Create an Agent with all tools registered (with descriptions)."""
    agent = Agent()

    # Driver tools
    agent.register_tool("reroute_driver", reroute_driver,
                        "Reroute a driver to a new destination and return ETA")
    agent.register_tool("assign_driver_task", assign_driver_task,
                        "Assign a short task to an idle driver")
    agent.register_tool("calculate_alternative_routes", calculate_alternative_routes,
                        "Get main + alternative routes between two points")
    agent.register_tool("exonerate_driver", exonerate_driver,
                        "Clear a driver of fault after evidence analysis")

    # Merchant tools
    agent.register_tool("get_merchant_status", get_merchant_status,
                        "Check merchant availability, prep time, and overload status")
    agent.register_tool("get_nearby_merchants", get_nearby_merchants,
                        "Find nearby alternative merchants with prep times")

    # Customer tools
    agent.register_tool("notify_customer", notify_customer,
                        "Send a notification to the customer about delays or updates")
    agent.register_tool("suggest_alternative", suggest_alternative,
                        "Suggest alternative merchants to the customer")
    agent.register_tool("notify_resolution", notify_resolution,
                        "Notify customer of the final dispute resolution")
    agent.register_tool("offer_voucher", offer_voucher,
                        "Generate and send a discount voucher to the customer")

    # Mediation & dispute tools
    agent.register_tool("initiate_mediation_flow", initiate_mediation_flow,
                        "Open a mediation case for a disputed order")
    agent.register_tool("collect_evidence", collect_evidence,
                        "Collect photo/text evidence from a party")
    agent.register_tool("analyze_evidence", analyze_evidence,
                        "Analyze evidence to determine fault attribution")
    agent.register_tool("issue_instant_refund", issue_instant_refund,
                        "Instantly refund the customer")
    agent.register_tool("penalize_driver", penalize_driver,
                        "Apply a penalty to the at-fault driver")
    agent.register_tool("log_merchant_packaging_feedback", log_merchant_packaging_feedback,
                        "Log packaging feedback for the merchant")

    # Routing / TomTom tools
    agent.register_tool("get_route_eta", get_route_eta,
                        "Get ETA and distance between two coordinates")
    agent.register_tool("get_traffic_delay", get_traffic_delay,
                        "Get estimated traffic delay on a route")
    agent.register_tool("search_nearby", search_nearby,
                        "Search nearby points of interest")

    # Composite scenario tools
    agent.register_tool("handle_recipient_unavailable", handle_recipient_unavailable,
                        "Full workflow for GrabExpress recipient-unavailable scenario")
    agent.register_tool("handle_major_traffic_obstruction", handle_major_traffic_obstruction,
                        "Full workflow for GrabCar traffic-obstruction scenario")

    return agent


def get_agent() -> Agent:
    """Session-scoped singleton agent."""
    if "agent" not in st.session_state:
        st.session_state.agent = build_agent()
    return st.session_state.agent


# ── Page config (called exactly once) ───────────────────────────────────────
st.set_page_config(page_title="Project Synapse", page_icon="🧠", layout="wide")

# ── Session state defaults ───────────────────────────────────────────────────
for key, default in {
    "page": "home",
    "collected_evidence": [],
    "route_data": None,
    "nearby_restaurants": None,
    "express_result": None,
    "car_result": None,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default


# ══════════════════════════════════════════════════════════════════════════════
# HOME PAGE
# ══════════════════════════════════════════════════════════════════════════════

def render_home():
    st.markdown("""
    <style>
        .main-title { font-size: 4.5rem; font-weight: 800; color: #00A382;
                      text-align: center; padding-top: 2rem; letter-spacing: 3px; }
        .subtitle   { font-size: 2rem; color: #ccc; text-align: center; margin-bottom: 2rem; }
        .card       { background: #2c2c2c; border-radius: 16px; padding: 1.5rem;
                      box-shadow: 0 4px 8px rgba(0,0,0,0.3); margin-bottom: 1.5rem; }
        .card h3    { color: #00A382; text-align: center; font-size: 1.6rem; }
        .card p, .card li { color: #eaeaea; font-size: 1rem; line-height: 1.6; }
        .about      { background: linear-gradient(135deg, #00A382 30%, #2c2c2c 70%);
                      padding: 2.5rem; border-radius: 16px; color: #fff;
                      margin: 1.5rem 0; text-align: center; }
        .about h2   { font-size: 2.2rem; margin-bottom: 1rem; }
        .about p    { font-size: 1.05rem; color: #eaeaea; text-align: justify; margin-bottom: 1rem; }
        .stButton>button { background-color: #00A382; color: white; border-radius: 25px;
                           padding: 0.75rem 2.5rem; font-size: 1.1rem; font-weight: bold;
                           border: none; text-transform: uppercase; }
        .stButton>button:hover { background-color: #007A63; }
    </style>
    """, unsafe_allow_html=True)

    st.markdown('<p class="main-title">Project Synapse</p>', unsafe_allow_html=True)
    st.markdown('<p class="subtitle">AI-Powered Last-Mile Coordinator for Grab</p>', unsafe_allow_html=True)

    st.markdown("""
    <div class="about">
        <h2>About</h2>
        <p>
            Last-mile delivery is plagued by unpredictable, real-time disruptions that
            rule-based systems cannot handle. Project Synapse is an <b>autonomous AI agent</b>
            that reasons about disruptions, orchestrates digital tools, and formulates
            multi-step resolution plans — acting like a human coordinator, but instantly
            and at scale.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### Key Scenarios")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("""<div class="card"><h3>🍔 GrabFood</h3><p>
        <b>Merchant overloaded</b> — 40 min prep time.<br>
        <ul><li>Proactively notifies the customer</li>
        <li>Assigns driver a short nearby task</li>
        <li>Suggests alternative merchants</li></ul></p></div>""", unsafe_allow_html=True)
    with c2:
        st.markdown("""<div class="card"><h3>📦 GrabExpress</h3><p>
        <b>Recipient unavailable</b> for package.<br>
        <ul><li>Contacts recipient via chat</li>
        <li>Suggests safe drop-off (concierge)</li>
        <li>Finds nearby parcel lockers</li></ul></p></div>""", unsafe_allow_html=True)
    with c3:
        st.markdown("""<div class="card"><h3>🚗 GrabCar</h3><p>
        <b>Sudden traffic obstruction</b>.<br>
        <ul><li>Detects obstruction in real-time</li>
        <li>Calculates fastest alternative route</li>
        <li>Notifies passenger and driver</li></ul></p></div>""", unsafe_allow_html=True)

    st.write("")
    col_l, col_c, col_r = st.columns([1, 2, 1])
    with col_c:
        if st.button("Launch the Synapse Agent Demo", use_container_width=True):
            st.session_state.page = "demo"
            st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# DEMO PAGE
# ══════════════════════════════════════════════════════════════════════════════

def render_demo():
    agent = get_agent()

    # ── Sidebar ──────────────────────────────────────────────────────────
    with st.sidebar:
        st.header("Runtime Configuration")
        provider = st.selectbox("LLM Provider", ["mock", "gemini", "openai"], index=0)
        verbose = st.checkbox("Show raw LLM output (debug)", value=False)
        with st.expander("API Keys"):
            st.caption("Keys are stored in session memory only.")
            gk = st.text_input("Gemini API key", type="password")
            ok = st.text_input("OpenAI API key", type="password")
        if st.button("Back to Home"):
            st.session_state.page = "home"
            st.rerun()

    if gk:
        os.environ["GEMINI_API_KEY"] = gk
    if ok:
        os.environ["OPENAI_API_KEY"] = ok
    os.environ["LLM_PROVIDER"] = provider

    # ── Tabs ─────────────────────────────────────────────────────────────
    st.title("Project Synapse")
    st.caption("Agentic Last-Mile Coordinator — Prototype Demo")

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "Scenario Playground",
        "Evidence & Mediation",
        "Driver Map & Reroute",
        "GrabExpress",
        "GrabCar",
    ])

    # ── TAB 1: Scenario Playground ───────────────────────────────────────
    with tab1:
        st.header("Scenario Playground")
        st.markdown(
            "Describe a disruption in natural language. The agent will reason, "
            "select tools, execute them, and produce a resolution."
        )
        with st.container(border=True):
            scenario = st.text_area(
                "Disruption Scenario", height=100,
                value=(
                    "Restaurant overloaded — prep time 40 min; driver waiting; "
                    "customer worried about delay. Order: order_001. "
                    "Driver: driver_123. Merchant: merchant_123."
                ),
            )
            c1, c2 = st.columns([3, 1])
            with c1:
                max_steps = st.slider("Max agent steps", 1, 10, 6)
            with c2:
                st.write("")
                st.write("")
                run_btn = st.button("Run Agent", use_container_width=True, key="run_playground")

        if run_btn:
            with st.spinner("Agent is reasoning and executing..."):
                result = agent.run(scenario, max_steps=max_steps)

            if "error" in result:
                st.error(f"Agent error: {result['error']}")
                if verbose:
                    st.code(result.get("raw", ""), language="text")
            else:
                st.success("Agent run completed.")
                left, right = st.columns(2)

                with left:
                    with st.container(border=True):
                        st.subheader("LLM Reasoning")
                        for i, t in enumerate(result.get("llm_plan", {}).get("thoughts", []), 1):
                            st.markdown(f"**{i}.** {t}")

                        st.subheader("Planned Actions")
                        for a in result.get("llm_plan", {}).get("actions", []):
                            st.markdown(f"`{a.get('tool')}` — args: `{a.get('args')}`")

                with right:
                    with st.container(border=True):
                        st.subheader("Execution Trace")
                        for o in result.get("observations", []):
                            label = o.get("tool", "unknown")
                            summary = o.get("result_summary") or o.get("error", "")
                            with st.expander(f"**{label}** -> {summary}", expanded=False):
                                st.code(pretty_json(o.get("raw")), language="json")

                        st.subheader("Final Decision")
                        fd = result.get("final_decision", {})
                        st.info(fd.get("final_plan", ""))
                        if fd.get("closing_actions"):
                            st.markdown("**Closing actions:**")
                            for ca in fd["closing_actions"]:
                                st.write(f"- `{ca.get('tool')}` {ca.get('args', {})}")

                if verbose:
                    with st.expander("Raw result"):
                        st.json(result)

    # ── TAB 2: Evidence & Mediation ──────────────────────────────────────
    with tab2:
        st.header("Evidence & Mediation")
        st.markdown("Upload photo evidence and run the analysis pipeline.")

        c_left, c_right = st.columns(2)

        with c_left:
            with st.container(border=True):
                st.subheader("Upload Evidence")
                order_id_med = st.text_input("Order ID", "order_002", key="med_order")
                party = st.selectbox("Uploading party", ["customer", "driver"])
                file_u = st.file_uploader("Photo evidence", type=["png", "jpg", "jpeg"])
                if file_u:
                    st.image(file_u, caption="Preview", width=250)

                if st.button("Collect Evidence", use_container_width=True):
                    if not file_u:
                        st.error("Upload a photo first.")
                    else:
                        with tempfile.NamedTemporaryFile(
                            delete=False, suffix=os.path.splitext(file_u.name)[1]
                        ) as tmp:
                            tmp.write(file_u.read())
                            evidence_path = tmp.name
                        try:
                            res = collect_evidence(
                                order_id=order_id_med,
                                party=party,
                                evidence_type="photo",
                                evidence_data=evidence_path,
                            )
                            st.success("Evidence collected.")
                            st.session_state.collected_evidence.append(res)
                            st.rerun()
                        except Exception as e:
                            st.exception(e)
                        finally:
                            if os.path.exists(evidence_path):
                                os.unlink(evidence_path)

        with c_right:
            with st.container(border=True):
                st.subheader("Analyze Evidence")
                st.markdown(f"Run analysis for order **{order_id_med}**.")
                if st.button("Analyze All Evidence", use_container_width=True):
                    order_ev = [
                        ev for ev in st.session_state.collected_evidence
                        if ev.get("order_id") == order_id_med
                    ]
                    if not order_ev:
                        st.warning(f"No evidence collected yet for '{order_id_med}'.")
                    else:
                        with st.spinner("Analyzing..."):
                            out = analyze_evidence(order_id=order_id_med, evidences=order_ev)
                        st.success("Analysis complete.")
                        st.json(out)

                st.divider()
                if st.button("Clear Evidence Log", use_container_width=True):
                    st.session_state.collected_evidence = []
                    st.rerun()

        with st.expander("Evidence Log", expanded=True):
            if not st.session_state.collected_evidence:
                st.info("No evidence collected yet.")
            else:
                st.json(st.session_state.collected_evidence)

    # ── TAB 3: Driver Map & Reroute ──────────────────────────────────────
    with tab3:
        st.header("Driver Map & Reroute")
        st.markdown("Visualize routes and find nearby POIs using the routing engine.")

        with st.container(border=True):
            mc1, mc2 = st.columns(2)
            with mc1:
                origin_str = st.text_input("Origin (lat,lon)", "1.29027,103.851959")
            with mc2:
                dest_str = st.text_input("Destination (lat,lon)", "1.28339,103.86022")

            b1, b2, b3 = st.columns(3)
            if b1.button("Visualize Route", use_container_width=True):
                st.session_state.nearby_restaurants = None
                try:
                    o_lat, o_lon = map(float, origin_str.split(","))
                    d_lat, d_lon = map(float, dest_str.split(","))
                    with st.spinner("Calculating routes..."):
                        st.session_state.route_data = calculate_alternative_routes(
                            (o_lat, o_lon), (d_lat, d_lon)
                        )
                except Exception as e:
                    st.session_state.route_data = None
                    st.error(str(e))

            if b2.button("Find Nearby Restaurants", use_container_width=True):
                st.session_state.route_data = None
                try:
                    o_lat, o_lon = map(float, origin_str.split(","))
                    with st.spinner("Searching..."):
                        st.session_state.nearby_restaurants = search_nearby(o_lat, o_lon, query="restaurant")
                except Exception as e:
                    st.session_state.nearby_restaurants = None
                    st.error(str(e))

            if b3.button("Clear", use_container_width=True):
                st.session_state.route_data = None
                st.session_state.nearby_restaurants = None
                st.rerun()

        # Render route map
        if st.session_state.route_data:
            rd = st.session_state.route_data
            if "error" in rd or not rd.get("routes"):
                st.error("Could not retrieve route.")
                st.json(rd)
            else:
                main_route = rd["routes"][0]
                o_coords = (rd["origin"]["lat"], rd["origin"]["lon"])
                d_coords = (rd["destination"]["lat"], rd["destination"]["lon"])

                st.subheader("Route Summary")
                m1, m2, m3 = st.columns(3)
                m1.metric("Distance", f"{main_route.get('distance_km', 0)} km")
                m2.metric("ETA", f"{main_route.get('eta_minutes', 0)} min")
                m3.metric("Traffic Delay", f"{main_route.get('traffic_delay_minutes', 0)} min")

                m = folium.Map(location=o_coords, zoom_start=14)
                folium.Marker(o_coords, popup="Origin", icon=folium.Icon(color="green", icon="play")).add_to(m)
                folium.Marker(d_coords, popup="Destination", icon=folium.Icon(color="red", icon="stop")).add_to(m)
                colors = ["blue", "purple", "orange"]
                for i, route in enumerate(rd["routes"]):
                    pts = route.get("geometry", [])
                    if pts:
                        path = [(p["latitude"], p["longitude"]) for p in pts]
                        folium.PolyLine(
                            path, tooltip=f"Route {i+1}",
                            color=colors[i % len(colors)],
                            weight=max(2, 7 - i * 2), opacity=0.8,
                        ).add_to(m)
                st_folium(m, use_container_width=True, height=500)

                with st.expander("Raw route data"):
                    st.json(rd)

        # Render nearby restaurants
        if st.session_state.nearby_restaurants:
            st.subheader("Nearby Restaurants")
            nr = st.session_state.nearby_restaurants
            if "error" in nr or not nr.get("results"):
                st.error("Could not retrieve nearby restaurants.")
                st.json(nr)
            else:
                for r in nr.get("results", []):
                    st.markdown(f"- **{r.get('name')}** (est. prep ~ {r.get('est_prep_min')} min)")
                with st.expander("Raw search data"):
                    st.json(nr)

    # ── TAB 4: GrabExpress ───────────────────────────────────────────────
    with tab4:
        st.header("GrabExpress: Recipient Unavailable")
        st.markdown("Handles the workflow when a delivery recipient cannot be reached.")
        with st.container(border=True):
            ge_order = st.text_input("Order ID", "ORD_EXP_001", key="ge_order")
            ge_lat = st.number_input("Recipient Latitude", value=1.29027, format="%.6f", key="ge_lat")
            ge_lon = st.number_input("Recipient Longitude", value=103.851959, format="%.6f", key="ge_lon")
            if st.button("Run Express Agent", use_container_width=True, key="run_express"):
                with st.spinner("Express agent resolving..."):
                    st.session_state.express_result = handle_recipient_unavailable(ge_order, ge_lat, ge_lon)

        if st.session_state.express_result:
            res = st.session_state.express_result
            st.subheader("Resolution")
            st.success(res["resolution"].get("summary", res["resolution"].get("status", "Done")))
            with st.expander("Full resolution details"):
                st.json(res["resolution"])
            st.subheader("Reasoning Trace")
            for i, step in enumerate(res["trace"]):
                with st.expander(f"Step {i+1}: {step.get('action', 'N/A')}"):
                    st.json(step)

    # ── TAB 5: GrabCar ──────────────────────────────────────────────────
    with tab5:
        st.header("GrabCar: Sudden Traffic Obstruction")
        st.markdown("Finds the best alternative route when a major road blockage occurs.")
        with st.container(border=True):
            gc1, gc2 = st.columns(2)
            with gc1:
                st.markdown("**Origin**")
                gc_olat = st.number_input("Origin Lat", value=1.290270, format="%.6f", key="gc_olat")
                gc_olon = st.number_input("Origin Lon", value=103.851959, format="%.6f", key="gc_olon")
            with gc2:
                st.markdown("**Destination**")
                gc_dlat = st.number_input("Dest Lat", value=1.2833, format="%.6f", key="gc_dlat")
                gc_dlon = st.number_input("Dest Lon", value=103.8603, format="%.6f", key="gc_dlon")
            if st.button("Run Car Agent", use_container_width=True, key="run_car"):
                with st.spinner("Car agent calculating..."):
                    st.session_state.car_result = handle_major_traffic_obstruction(
                        (gc_olat, gc_olon), (gc_dlat, gc_dlon)
                    )

        if st.session_state.car_result:
            res = st.session_state.car_result
            st.subheader("Resolution")
            st.info(res["resolution"].get("summary", res["resolution"].get("status", "Done")))
            with st.expander("Full resolution details"):
                st.json(res["resolution"])
            st.subheader("Reasoning Trace")
            for i, step in enumerate(res["trace"]):
                with st.expander(f"Step {i+1}: {step.get('action', 'N/A')}"):
                    st.json(step)


# ══════════════════════════════════════════════════════════════════════════════
# ROUTER
# ══════════════════════════════════════════════════════════════════════════════

if st.session_state.page == "home":
    render_home()
else:
    render_demo()
