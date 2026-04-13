# src/llm/llm_provider.py
import os
import json
import logging
import requests
from typing import Optional, Dict, Any

from src.llm import credentials

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ============================================================
# Base provider interface
# ============================================================
class BaseLLMProvider:
    def generate(
        self,
        prompt: str,
        *,
        model: Optional[str] = None,
        max_tokens: int = 1024,
        temperature: float = 0.2
    ) -> str:
        """Return plain text response from the LLM (or JSON string on structured fallback)."""
        raise NotImplementedError()

# ============================================================
# Gemini Provider (Generative Language REST)
# ============================================================
class GeminiProvider(BaseLLMProvider):
    def __init__(self, api_key: Optional[str] = None, default_model: str = "gemini-2.5-flash"):
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY") or getattr(credentials, "GEMINI_API_KEY", None)
        self.model = default_model
        if not self.api_key:
            logger.warning("GeminiProvider initialized without API key - calls will fail until configured.")

    def _extract_text_from_response(self, data: Dict[str, Any]) -> str:
        """Robust extraction of generated text from nested Gemini JSON response."""
        # Typical Gemini response structure
        # "candidates": [{"content": {"parts": [{"text": "..."}], ...}, ... }]
        candidates = data.get("candidates", [])
        for c in candidates:
            content = c.get("content", {})
            if isinstance(content, dict):
                parts = content.get("parts", [])
                for part in parts:
                    if isinstance(part, dict) and "text" in part:
                        text = part["text"]
                        if isinstance(text, str):
                            return text
            # Other possible locations
            if "text" in c:
                text = c["text"]
                if isinstance(text, str):
                    return text
        # Fallback to top-level output, response, result, text as string
        for k in ("output", "response", "result", "text"):
            v = data.get(k)
            if isinstance(v, str):
                return v
        # If not found, return pretty JSON for caller inspection
        return json.dumps(data, indent=2)

    def generate(
        self,
        prompt: str,
        *,
        model: Optional[str] = None,
        max_tokens: int = 1024,
        temperature: float = 0.2
    ) -> str:
        """Call Gemini REST generateContent endpoint and return text (or JSON string on error)."""
        if not self.api_key:
            return json.dumps({"error": "gemini_no_key", "message": "No GEMINI_API_KEY configured"})

        model = model or self.model
        base = "https://generativelanguage.googleapis.com/v1beta"
        url = f"{base}/models/{model}:generateContent?key={self.api_key}"

        body = {
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": prompt}]
                }
            ],
            "generationConfig": {
                "temperature": float(temperature),
                "maxOutputTokens": int(max_tokens)
            }
        }

        headers = {"Content-Type": "application/json"}
        try:
            r = requests.post(url, headers=headers, json=body, timeout=15)
            r.raise_for_status()
            data = r.json()
            text = self._extract_text_from_response(data)
            return text if text else json.dumps(data, indent=2)
        except requests.HTTPError as he:
            msg = f"HTTPError: {he} - response_text: {getattr(he.response, 'text', '')}"
            logger.warning("Gemini API HTTPError: %s", msg)
            return json.dumps({"error": "gemini_request_failed", "message": msg})
        except Exception as e:
            logger.exception("Gemini generate failed: %s", e)
            return json.dumps({"error": "gemini_request_failed", "message": str(e)})


# ============================================================
# OpenAI Provider (REST)
# ============================================================
class OpenAIProvider(BaseLLMProvider):
    def __init__(self, api_key: Optional[str] = None, default_model: str = "gpt-4o-mini"):
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY") or getattr(credentials, "OPENAI_API_KEY", None)
        self.model = default_model
        if not self.api_key:
            logger.warning("OpenAIProvider initialized without API key - calls will fail until configured.")

    def generate(
        self,
        prompt: str,
        *,
        model: Optional[str] = None,
        max_tokens: int = 1024,
        temperature: float = 0.2
    ) -> str:
        if not self.api_key:
            return json.dumps({"error": "openai_no_key", "message": "No OPENAI_API_KEY configured"})

        model = model or self.model
        url = "https://api.openai.com/v1/chat/completions"
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": "You are an expert logistics coordinator. Return JSON only."},
                {"role": "user", "content": prompt}
            ],
            "temperature": float(temperature),
            "max_tokens": int(max_tokens)
        }

        try:
            r = requests.post(url, headers=headers, json=payload, timeout=15)
            r.raise_for_status()
            resp = r.json()
            choices = resp.get("choices") or []
            if choices:
                # Chat style: choices[0].message.content
                msg = choices[0].get("message", {}) or {}
                text = msg.get("content") or choices[0].get("text") or ""
                return text
            # fallback: return full json
            return json.dumps(resp, indent=2)
        except requests.HTTPError as he:
            msg = f"HTTPError: {he} - response_text: {getattr(he.response, 'text', '')}"
            logger.warning("OpenAI API HTTPError: %s", msg)
            return json.dumps({"error": "openai_request_failed", "message": msg})
        except Exception as e:
            logger.exception("OpenAI generate failed: %s", e)
            return json.dumps({"error": "openai_request_failed", "message": str(e)})


# ============================================================
# Mock Provider (offline deterministic behavior)
# ============================================================
class MockProvider(BaseLLMProvider):
    """Deterministic offline provider for demos and testing."""

    def generate(
        self,
        prompt: str,
        *,
        model: str = None,
        max_tokens: int = 2048,
        temperature: float = 0.0,
    ) -> str:
        lc = (prompt or "").lower()

        # ── Handle reflection / follow-up prompts ──
        if "observations" in lc and "closing_actions" in lc:
            return json.dumps({
                "final_plan": "All actions executed. Customer notified, driver reassigned, and resolution logged.",
                "closing_actions": [],
            })

        # Extract just the scenario portion for keyword matching
        # (tool descriptions also contain keywords like "prep time" that would false-match)
        scenario_marker = "disruption scenario:"
        scenario_section = lc[lc.index(scenario_marker):] if scenario_marker in lc else lc

        # ── Scenario: Packaging dispute / damage / spill (check FIRST — more specific) ──
        if "spill" in scenario_section or "damage" in scenario_section or "dispute" in scenario_section:
            return json.dumps({
                "thoughts": [
                    "Dispute reported — need evidence from both parties.",
                    "Collect photo evidence from driver and customer.",
                    "Analyze evidence to determine fault (merchant vs driver).",
                    "If merchant at fault -> refund customer & log feedback.",
                    "If driver at fault -> refund customer & apply penalty.",
                ],
                "actions": [
                    {"tool": "initiate_mediation_flow", "args": {"order_id": "order_002"}},
                    {"tool": "collect_evidence", "args": {"order_id": "order_002", "party": "driver", "evidence_type": "photo"}},
                    {"tool": "collect_evidence", "args": {"order_id": "order_002", "party": "customer", "evidence_type": "photo"}},
                    {"tool": "analyze_evidence", "args": {"order_id": "order_002"}},
                ],
                "final_thoughts": "Resolve dispute based on evidence analysis.",
            })

        # ── Scenario: Overloaded merchant / long prep time ──
        if "prep time" in scenario_section or "overload" in scenario_section:
            return json.dumps({
                "thoughts": [
                    "Merchant prep_time is high — avoid long customer wait.",
                    "Notify customer proactively with an honest ETA.",
                    "Reassign idle driver to a short GrabMart task while waiting.",
                    "Suggest nearby alternatives so customer can switch if they prefer.",
                ],
                "actions": [
                    {"tool": "get_merchant_status", "args": {"merchant_id": "merchant_123"}},
                    {"tool": "notify_customer", "args": {"order_id": "order_001", "message": "Kitchen is busy — estimated 40 min. We're finding alternatives for you."}},
                    {"tool": "get_nearby_merchants", "args": {"lat": 1.29027, "lon": 103.851959, "query": "restaurant"}},
                    {"tool": "assign_driver_task", "args": {"driver_id": "driver_456", "task": "Short GrabMart delivery nearby"}},
                ],
                "final_thoughts": "Offer alternatives to customer; reduce driver idle time with a micro-task.",
            })

        # ── Fallback: generic ──
        return json.dumps({
            "thoughts": ["Gathering context on the disruption."],
            "actions": [],
            "final_thoughts": "No specific disruption pattern detected — monitoring.",
        })


# ============================================================
# Fallback wrapper: primary then fallback
# ============================================================
class FallbackProvider(BaseLLMProvider):
    def __init__(self, primary: BaseLLMProvider, fallback: BaseLLMProvider):
        self.primary = primary
        self.fallback = fallback

    @staticmethod
    def _is_error_text(text: str) -> bool:
        if not text:
            return True
        # if provider returned JSON error, parse and detect
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict) and ("error" in parsed or parsed.get("error")):
                return True
        except Exception:
            # not JSON -> assume it's text (probably good)
            return False
        return False

    def generate(self, prompt: str, *, model: str = None, max_tokens: int = 2048, temperature: float = 0.2) -> str:
        try:
            txt = self.primary.generate(prompt, model=model, max_tokens=max_tokens, temperature=temperature)
            if self._is_error_text(txt):
                logger.warning("Primary LLM returned error/empty; falling back to mock. Primary response: %s", txt[:400])
                return self.fallback.generate(prompt, model=model, max_tokens=max_tokens, temperature=temperature)
            return txt
        except Exception as e:
            logger.exception("Primary provider raised exception, using fallback: %s", e)
            return self.fallback.generate(prompt, model=model, max_tokens=max_tokens, temperature=temperature)


# ============================================================
# Factory
# ============================================================
class LLMFactory:
    @staticmethod
    def create(provider_name: Optional[str] = None) -> BaseLLMProvider:
        provider_name = provider_name or os.environ.get("LLM_PROVIDER") or getattr(credentials, "DEFAULT_PROVIDER", None) or "mock"
        pname = provider_name.lower()

        fallback = MockProvider()

        if pname in ("gemini", "google", "google-gemini"):
            primary = GeminiProvider()
            return FallbackProvider(primary, fallback)
        if pname in ("openai", "gpt"):
            primary = OpenAIProvider()
            return FallbackProvider(primary, fallback)

        # default: mock
        return MockProvider()
