# Project Synapse — Agentic Last-Mile Coordinator

An autonomous AI agent that resolves last-mile delivery disruptions for Grab in real time. Built for **GrabHack: Campus Edition**.

Instead of rule-based alerts, Synapse **reasons** about disruptions, **orchestrates** digital tools, and **executes** multi-step resolution plans — acting like a human logistics coordinator, but instantly and at scale.

---

## Architecture

```
┌──────────────────────────────────────────────────────────┐
│                  Streamlit UI (streamlit_app.py)          │
│   Home page  ·  Scenario Playground  ·  Evidence tab     │
│   Driver Map  ·  GrabExpress tab  ·  GrabCar tab         │
└────────────────────────┬─────────────────────────────────┘
                         │
┌────────────────────────▼─────────────────────────────────┐
│               Agent Core (src/agent/agent_core.py)        │
│                                                           │
│  ┌─────────┐   ┌─────────┐   ┌──────────┐   ┌─────────┐ │
│  │ PERCEIVE│──▶│  PLAN   │──▶│ EXECUTE  │──▶│ REFLECT │ │
│  │scenario │   │LLM picks│   │tools run │   │LLM      │ │
│  │  input  │   │actions  │   │sequentially  │reviews & │ │
│  └─────────┘   └─────────┘   └──────────┘   │closes   │ │
│                                              └─────────┘ │
│  ToolRegistry: typed params, descriptions, introspection │
└────────────────────────┬─────────────────────────────────┘
                         │ calls registered tools
┌────────────────────────▼─────────────────────────────────┐
│                    Tool Layer (src/tools/)                 │
│                                                           │
│  driver_tools.py     — reroute, assign task, alt routes   │
│  merchant_tools.py   — status, nearby merchants           │
│  customer_tools.py   — notify, suggest, vouchers          │
│  mediation_tools.py  — evidence collect & analyze         │
│  dispute_tools.py    — refund, penalize, exonerate        │
│  express_tools.py    — recipient-unavailable workflow      │
│  car_tools.py        — traffic-obstruction workflow        │
│  tomtom_client.py    — routing, traffic, POI search       │
└────────────────────────┬─────────────────────────────────┘
                         │
┌────────────────────────▼─────────────────────────────────┐
│                LLM Provider (src/llm/)                    │
│                                                           │
│  GeminiProvider  ·  OpenAIProvider  ·  MockProvider        │
│  FallbackProvider — auto-fallback to mock on errors       │
└──────────────────────────────────────────────────────────┘
```

### Agent Loop (ReAct Pattern)

1. **Perceive** — receives a natural-language disruption scenario
2. **Plan** — LLM reasons step-by-step and selects tools + arguments
3. **Execute** — tools are called sequentially; observations are logged
4. **Reflect** — LLM reviews results, decides on closing actions
5. **Close** — closing actions are executed; final resolution is returned

Every step is captured in a structured trace for full observability.

---

## Scenarios Supported

| Service | Disruption | Agent Actions |
|---------|-----------|---------------|
| **GrabFood** | Merchant overloaded (40 min prep) | Check status → notify customer → suggest alternatives → assign driver a micro-task |
| **GrabFood** | Packaging dispute (spilled drink) | Open mediation → collect evidence from both parties → analyze fault → refund/penalize |
| **GrabExpress** | Recipient unavailable | Contact recipient → suggest safe drop-off → find nearby locker → notify |
| **GrabCar** | Major traffic obstruction | Detect congestion → calculate alternative route → notify passenger & driver |

---

## Quick Start

### Prerequisites

- Python 3.9+
- (Optional) API keys for [Google Gemini](https://aistudio.google.com/apikey), [OpenAI](https://platform.openai.com/api-keys), or [TomTom](https://developer.tomtom.com/)

### Setup

```bash
# Clone the repo
git clone https://github.com/<your-username>/project-synapse.git
cd project-synapse

# Create a virtual environment
python -m venv venv
source venv/bin/activate        # Linux/Mac
# venv\Scripts\activate          # Windows

# Install dependencies
pip install -r requirements.txt

# Configure API keys (or skip to use mock mode)
cp .env.example .env
# Edit .env with your keys
```

### Run

```bash
# Launch the web UI
streamlit run streamlit_app.py

# Or run the CLI test harness
python test_core.py
```

The app works fully in **mock mode** (no API keys required) — great for demos and development.

---

## Project Structure

```
project-synapse/
├── streamlit_app.py          # Main web application (Streamlit)
├── test_core.py              # End-to-end agent test harness
├── test_*.py                 # Unit tests for individual tools
├── requirements.txt          # Python dependencies
├── .env.example              # Template for environment variables
├── .gitignore
├── src/
│   ├── agent/
│   │   └── agent_core.py     # ReAct agent loop + tool registry
│   ├── llm/
│   │   ├── credentials.py    # Loads API keys from environment
│   │   └── llm_provider.py   # Gemini / OpenAI / Mock providers
│   └── tools/
│       ├── tomtom_client.py   # TomTom routing & search API
│       ├── driver_tools.py    # Driver rerouting & task assignment
│       ├── merchant_tools.py  # Merchant status & alternatives
│       ├── customer_tools.py  # Customer notifications & vouchers
│       ├── mediation_tools.py # Evidence collection & analysis
│       ├── dispute_tools.py   # Refunds, penalties, resolution
│       ├── express_tools.py   # GrabExpress recipient workflow
│       └── car_tools.py       # GrabCar traffic workflow
└── README.md
```

---

## Tech Stack

- **Agent framework** — Custom ReAct loop (no LangChain dependency)
- **LLM** — Google Gemini 2.5 Flash / OpenAI GPT-4o-mini / Mock
- **Routing** — TomTom Maps API (with mock fallback)
- **UI** — Streamlit + Folium maps
- **Language** — Python 3.9+

---

## How It Works Under the Hood

### Tool Registry

Tools are registered with typed parameter metadata, so the LLM prompt includes function signatures — not just names:

```
- get_merchant_status(merchant_id: str): Check merchant availability and prep time
- reroute_driver(driver_id: str, new_destination: tuple, current_location: tuple): Reroute a driver
```

### LLM Integration

The agent sends structured prompts and expects JSON responses:

```json
{
  "thoughts": ["Merchant is overloaded...", "Need to notify customer..."],
  "actions": [
    {"tool": "get_merchant_status", "args": {"merchant_id": "m_123"}},
    {"tool": "notify_customer", "args": {"order_id": "o_001", "message": "..."}}
  ],
  "final_thoughts": "Customer informed, alternatives ready."
}
```

### Fallback Design

Every layer has graceful degradation:
- **LLM**: Gemini → OpenAI → Mock (deterministic responses)
- **Routing**: TomTom API → Mock (distance-based estimates)
- **Tools**: Real execution → Error capture with structured logging

---

## License

MIT
