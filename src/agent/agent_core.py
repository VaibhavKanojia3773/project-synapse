# src/agent/agent_core.py
"""
Project Synapse — Agentic Core

Implements a ReAct-style (Reason + Act) autonomous agent loop:
  1. PERCEIVE  — receive a disruption scenario
  2. PLAN      — LLM reasons over available tools and produces a step-by-step action plan
  3. EXECUTE   — tools are called sequentially; observations are collected
  4. REFLECT   — LLM reviews observations and decides on closing actions
  5. CLOSE     — closing actions are executed and a final resolution is returned

The agent supports dynamic tool registration with descriptions, structured
logging of every decision, and graceful fallback on parse / execution errors.
"""

import json
import time
import inspect
import logging
from typing import Callable, Dict, Any, List, Optional

from src.llm.llm_provider import LLMFactory

logger = logging.getLogger("synapse.agent")

# ---------------------------------------------------------------------------
# Structured event log — persists across runs within the same process
# ---------------------------------------------------------------------------
AGENT_LOG_STORE: Dict[str, Any] = {"runs": [], "total_actions": 0}


class ToolRegistry:
    """Holds registered tools with metadata so the agent (and LLM) can
    understand what each tool does and what arguments it expects."""

    def __init__(self):
        self._tools: Dict[str, Dict[str, Any]] = {}

    def register(self, name: str, fn: Callable, description: str = ""):
        sig = inspect.signature(fn)
        params = {
            p.name: {
                "type": str(p.annotation.__name__) if p.annotation != inspect.Parameter.empty else "any",
                "required": p.default is inspect.Parameter.empty,
            }
            for p in sig.parameters.values()
        }
        self._tools[name] = {
            "fn": fn,
            "description": description or (fn.__doc__ or "").strip().split("\n")[0],
            "parameters": params,
        }

    def get(self, name: str) -> Optional[Callable]:
        entry = self._tools.get(name)
        return entry["fn"] if entry else None

    def describe_all(self) -> str:
        lines = []
        for name, meta in self._tools.items():
            param_parts = []
            for pname, pinfo in meta["parameters"].items():
                req = " (required)" if pinfo["required"] else " (optional)"
                param_parts.append(f"{pname}: {pinfo['type']}{req}")
            params_str = ", ".join(param_parts) if param_parts else "none"
            lines.append(f"- {name}({params_str}): {meta['description']}")
        return "\n".join(lines)

    @property
    def names(self) -> List[str]:
        return list(self._tools.keys())

    def __contains__(self, name: str) -> bool:
        return name in self._tools


class Agent:
    """Autonomous logistics agent powered by LLM reasoning and tool execution."""

    def __init__(self, llm_model: str = "gemini-2.5-flash", temperature: float = 0.2):
        self.registry = ToolRegistry()
        self.llm = LLMFactory.create()
        self.llm_model = llm_model
        self.temperature = temperature

    # ------------------------------------------------------------------
    # Public API — tool registration (backwards-compatible)
    # ------------------------------------------------------------------
    def register_tool(self, name: str, fn: Callable, description: str = ""):
        self.registry.register(name, fn, description)

    @property
    def tools(self) -> Dict[str, Callable]:
        """Backwards-compatible dict-like access to tool functions."""
        return {name: self.registry._tools[name]["fn"] for name in self.registry.names}

    # ------------------------------------------------------------------
    # LLM helpers
    # ------------------------------------------------------------------
    def _call_llm(self, prompt: str, max_tokens: int = 2048) -> str:
        return self.llm.generate(
            prompt, model=self.llm_model,
            temperature=self.temperature, max_tokens=max_tokens,
        )

    @staticmethod
    def _clean_json(text: str) -> str:
        """Strip markdown fences and isolate the JSON object."""
        cleaned = text.strip()
        # Remove ```json ... ``` wrapping
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`").strip()
            if cleaned.lower().startswith("json"):
                cleaned = cleaned[4:].strip()
        # Locate outermost braces
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            cleaned = cleaned[start : end + 1]
        return cleaned

    @staticmethod
    def _safe_parse(text: str) -> Optional[Dict]:
        try:
            return json.loads(text)
        except (json.JSONDecodeError, TypeError):
            return None

    # ------------------------------------------------------------------
    # Core agent loop
    # ------------------------------------------------------------------
    def run(self, scenario: str, max_steps: int = 6) -> Dict[str, Any]:
        run_id = f"run_{int(time.time())}"
        trace: List[Dict[str, Any]] = []
        observations: List[Dict[str, Any]] = []
        actions_executed: List[Dict[str, Any]] = []

        def _log(role: str, data: Dict[str, Any]):
            entry = {"role": role, "ts": int(time.time()), **data}
            trace.append(entry)

        # ── PHASE 1: PLAN ─────────────────────────────────────────────
        tools_desc = self.registry.describe_all()
        plan_prompt = (
            "You are Project Synapse, an autonomous last-mile logistics coordinator.\n"
            "Your job is to resolve delivery disruptions by reasoning step-by-step\n"
            "and calling the right tools.\n\n"
            f"Available tools:\n{tools_desc}\n\n"
            "INSTRUCTIONS:\n"
            "Return ONLY valid JSON (no markdown, no extra text). Schema:\n"
            "{\n"
            '  "thoughts": ["step-by-step reasoning..."],\n'
            '  "actions": [{"tool": "tool_name", "args": {...}}, ...],\n'
            '  "final_thoughts": "one-line summary of expected outcome"\n'
            "}\n\n"
            f"DISRUPTION SCENARIO:\n{scenario}\n"
        )

        _log("plan_request", {"prompt_length": len(plan_prompt)})
        raw_plan = self._call_llm(plan_prompt)
        plan = self._safe_parse(self._clean_json(raw_plan))

        if plan is None:
            _log("plan_parse_error", {"raw": raw_plan[:500]})
            return {
                "run_id": run_id,
                "error": "llm_parse_failed",
                "raw": raw_plan,
                "trace": trace,
            }

        _log("plan", {"thoughts": plan.get("thoughts", []), "action_count": len(plan.get("actions", []))})

        # ── PHASE 2: EXECUTE ──────────────────────────────────────────
        for idx, action in enumerate(plan.get("actions", [])[:max_steps]):
            tool_name = action.get("tool", "")
            args = action.get("args") or {}

            _log("action_start", {"index": idx, "tool": tool_name, "args": args})

            tool_fn = self.registry.get(tool_name)
            if tool_fn is None:
                obs = {"error": "tool_not_found", "tool": tool_name}
                _log("action_error", {"index": idx, **obs})
                observations.append(obs)
                continue

            try:
                result = tool_fn(**args)
            except TypeError as te:
                # Likely wrong arguments from LLM — try positional fallback
                try:
                    result = tool_fn(*args.values()) if args else tool_fn()
                except Exception:
                    result = {"error": "tool_exec_failed", "message": str(te)}
            except Exception as e:
                result = {"error": "tool_exec_failed", "message": str(e)}

            # Compact summary for the LLM reflection prompt
            summary_keys = ("eta_minutes", "distance_km", "status", "fault",
                            "resolution", "action", "message", "driver_id",
                            "order_id", "notification")
            result_summary = {k: result[k] for k in summary_keys if k in result}

            obs = {"tool": tool_name, "result_summary": result_summary, "raw": result}
            observations.append(obs)
            actions_executed.append({"tool": tool_name, "args": args, "result": obs})
            _log("action_done", {"index": idx, "tool": tool_name, "summary": result_summary})

            AGENT_LOG_STORE["total_actions"] += 1

        # ── PHASE 3: REFLECT & CLOSE ─────────────────────────────────
        reflect_prompt = (
            "You are Project Synapse. You planned and executed the following actions.\n"
            "Review the observations and decide what closing actions are needed.\n\n"
            f"OBSERVATIONS:\n{json.dumps(observations, default=str, indent=2)}\n\n"
            "Return ONLY valid JSON:\n"
            "{\n"
            '  "final_plan": "one-paragraph resolution summary",\n'
            '  "closing_actions": [{"tool": "tool_name", "args": {...}}, ...]\n'
            "}\n"
            "If no further actions are needed, return an empty closing_actions list.\n"
        )

        raw_reflect = self._call_llm(reflect_prompt)
        reflection = self._safe_parse(self._clean_json(raw_reflect))
        if reflection is None:
            reflection = {"final_plan": plan.get("final_thoughts", ""), "closing_actions": []}

        _log("reflection", {"final_plan": reflection.get("final_plan", "")})

        # Execute closing actions
        for idx, action in enumerate(reflection.get("closing_actions", [])[:max_steps]):
            tool_name = action.get("tool", "")
            args = action.get("args") or {}
            tool_fn = self.registry.get(tool_name)

            if tool_fn is None:
                _log("closing_action_skip", {"tool": tool_name, "reason": "not_found"})
                continue

            try:
                result = tool_fn(**args)
            except Exception as e:
                result = {"error": "closing_action_failed", "message": str(e)}

            actions_executed.append({"tool": tool_name, "args": args, "result": result, "phase": "closing"})
            _log("closing_action_done", {"index": idx, "tool": tool_name})

        # ── Persist run log ───────────────────────────────────────────
        run_record = {
            "run_id": run_id,
            "scenario": scenario[:200],
            "actions_count": len(actions_executed),
            "ts": int(time.time()),
        }
        AGENT_LOG_STORE["runs"].append(run_record)

        return {
            "run_id": run_id,
            "scenario": scenario,
            "llm_plan": plan,
            "trace": trace,
            "observations": observations,
            "actions_executed": actions_executed,
            "final_decision": reflection,
        }
