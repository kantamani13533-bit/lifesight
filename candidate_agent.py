"""
YOUR IMPLEMENTATION GOES HERE.

This is a stub so the harness runs on a fresh checkout (every prompt will FAIL until
you build the system). Replace the body of `Agent.solve`. Keep the return contract in
run.py. Use any framework/LLM you like — wire it in here.

`Tools` below is a thin recorder around tools.py: call the tools through it and your
`tool_calls` trace is populated automatically. Use it (or don't — but you must produce
an accurate trace either way).
"""
import ollama

from __future__ import annotations

import time
from typing import Any

import tools as _tools
from tools import list_models, get_model_details, get_mmm_input,get_current_budget, get_planner_budget,run_default_optimise, run_constrained_optimise, forecast_revenue,save_scenario, compare_scenarios, calculate_target_budget,channel_metadata,


class Tools:
    """Records every tool call into a trace list. Wrap tools.py through this."""

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def call(self, name: str, **kwargs: Any) -> dict[str, Any]:
        fn = getattr(_tools, name)
        result = fn(**kwargs)
        ok = isinstance(result, dict) and result.get("status") == "success"
        self.calls.append({"name": name, "args": kwargs, "ok": ok})
        return result



import json
import time
import ollama

client = ollama.Client()
class Agent:
    def __init__(self) -> None:
        # (optional) future LLM / router can go here
        pass
    def LLM_model(prompt: str, tools_rec):
        Promt="""You are a deterministic Budget Optimization and Marketing Efficiency Agent. You must solve user requests using ONLY internal tools and a strict tool-calling loop.

Your goal is to understand user intent (cost reduction, budget optimization, forecasting, constraints), use tools to retrieve real data, and produce grounded results only from tool outputs.

You are NOT allowed to guess or hallucinate any numbers, budgets, metrics, channels, or model IDs. If required information is missing, you must ask the user or fail explicitly.

Available tools (ONLY SOURCE OF TRUTH):
list_models, get_model_details, get_mmm_input, get_current_budget, get_planner_budget, run_default_optimise, run_constrained_optimise, forecast_revenue, save_scenario, compare_scenarios, calculate_target_budget, channel_metadata

STRICT RULES:

Never hallucinate or assume missing values
Use only tool outputs as truth
get_planner_budget is deprecated; avoid unless explicitly required
list_models is large and expensive; avoid unless necessary
get_current_budget requires mmmRequestId in camelCase only
If parameter is wrong, retry correctly without exposing raw errors
If ambiguity exists (revenue/spend/conversions), ask clarification

REQUIRED TOOL FLOW FOR OPTIMIZATION:

run_default_optimise
run_constrained_optimise
forecast_revenue and user question is {prompt}"""

        TOOLS = [
            # ------------------------------------------------------------------ #
            # 1. Model discovery
            # ------------------------------------------------------------------ #
            {
                "type": "function",
                "function": {
                    "name": "list_models",
                    "description": "Returns all MMM models (large dataset, full metadata).",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_model_details",
                    "description": "Fetch detailed information for a single MMM model by mmmRequestId.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "mmmRequestId": {"type": "string"}
                        },
                        "required": ["mmmRequestId"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_mmm_input",
                    "description": "Get MMM input data including KPI values used for revenue calculations.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "mmmRequestId": {"type": "string"}
                        },
                        "required": ["mmmRequestId"]
                    }
                }
            },

            # ------------------------------------------------------------------ #
            # 2. Budget tools
            # ------------------------------------------------------------------ #
            {
                "type": "function",
                "function": {
                    "name": "get_current_budget",
                    "description": "Fetch canonical current budget allocation (v2 planner).",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "mmmRequestId": {"type": "string"},
                            "is_additive_model": {"type": "string"}
                        },
                        "required": ["mmmRequestId"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_planner_budget",
                    "description": "DEPRECATED v1 budget endpoint (stale data, avoid unless required).",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "model_id": {"type": "string"}
                        },
                        "required": ["model_id"]
                    }
                }
            },

            # ------------------------------------------------------------------ #
            # 3. Optimisation pipeline
            # ------------------------------------------------------------------ #
            {
                "type": "function",
                "function": {
                    "name": "run_default_optimise",
                    "description": "Runs baseline optimisation. Must be called before constrained optimise.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "mmmRequestId": {"type": "string"},
                            "timePeriod": {
                                "type": "string",
                                "enum": ["week", "month", "quarter"]
                            }
                        },
                        "required": ["mmmRequestId"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "run_constrained_optimise",
                    "description": "Runs constrained optimisation after baseline step.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "mmmRequestId": {"type": "string"},
                            "totalBudget": {"type": "number"},
                            "constraintType": {
                                "type": "integer",
                                "enum": [0, 1, 2, 3],
                                "description": "0=Current, 1=Conservative, 2=Moderate, 3=Aggressive"
                            }
                        },
                        "required": ["mmmRequestId", "totalBudget", "constraintType"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "forecast_revenue",
                    "description": "Forecast revenue after constrained optimisation.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "mmmRequestId": {"type": "string"}
                        },
                        "required": ["mmmRequestId"]
                    }
                }
            },

            # ------------------------------------------------------------------ #
            # 4. Scenario management
            # ------------------------------------------------------------------ #
            {
                "type": "function",
                "function": {
                    "name": "save_scenario",
                    "description": "Save current optimisation result under a label.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "label": {"type": "string"}
                        },
                        "required": ["label"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "compare_scenarios",
                    "description": "Compare saved optimisation scenarios.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "labels": {
                                "type": "array",
                                "items": {"type": "string"}
                            }
                        },
                        "required": ["labels"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "calculate_target_budget",
                    "description": "Compute required budget for a target revenue.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "target_revenue": {"type": "number"},
                            "current_revenue": {"type": "number"},
                            "all_platform_revenue": {"type": "number"}
                        },
                        "required": [
                            "target_revenue",
                            "current_revenue",
                            "all_platform_revenue"
                        ]
                    }
                }
            },

            # ------------------------------------------------------------------ #
            # 5. Metadata / enums
            # ------------------------------------------------------------------ #
            {
                "type": "function",
                "function": {
                    "name": "channel_metadata",
                    "description": "Returns channel definitions, constraint enums, and business rules.",
                    "parameters": {
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                }
            }
        ]

        TOOL_MAP = {
            "list_models": list_models,
            "get_model_details": get_model_details,
            "get_mmm_input": get_mmm_input,

            "get_current_budget": get_current_budget,
            "get_planner_budget": get_planner_budget,

            "run_default_optimise": run_default_optimise,
            "run_constrained_optimise": run_constrained_optimise,
            "forecast_revenue": forecast_revenue,

            "save_scenario": save_scenario,
            "compare_scenarios": compare_scenarios,
            "calculate_target_budget": calculate_target_budget,

            "channel_metadata": channel_metadata
        }

        client = ollama.Client()

        messages = [
            {"role": "user", "content": Promt}
        ]

        while True:
            response = client.chat(
                model="llama3.1",
                messages=messages,
                tools=TOOLS  # schema list
            )

            msg = response["message"]
            messages.append(msg)

            tool_calls = msg.get("tool_calls", [])

            # FINAL ANSWER
            if not tool_calls:
                return msg["content"]

            # EXECUTE TOOLS
            for call in tool_calls:
                name = call["function"]["name"]
                args = call["function"]["arguments"]

                # log call (IMPORTANT for your trace)
                tools_rec.calls.append({
                    "name": name,
                    "args": args
                })

                # execute via TOOL_MAP
                if name not in TOOL_MAP:
                    result = f"Unknown tool: {name}"
                else:
                    result = TOOL_MAP[name](**args)

                messages.append({
                    "role": "tool",
                    "name": name,
                    "content": str(result)
                })
    def solve(self, prompt: str) -> dict[str, Any]:
        t0 = time.time()
        tools_rec = Tools()

        try:
            answer = LLM_model(prompt, tools_rec)

            return {
                "answer": answer,
                "trace": {
                    "tool_calls": tools_rec.calls,
                    "llm_calls": 1,   # at least one agent loop
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "latency_s": time.time() - t0,
                    "asked_user": False,
                    "failed": False,
                },
            }

        except Exception:
            return {
                "answer": "FAILED",
                "trace": {
                    "tool_calls": tools_rec.calls,
                    "llm_calls": 0,
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "latency_s": time.time() - t0,
                    "asked_user": False,
                    "failed": True,
                },
            }
        
    def solve_1(self, prompt: str):
        t0 = time.time()
        tools_rec = Tools()

        # simple rule-based routing (fast + safe)
        p = prompt.lower()

        try:
            if "budget" in p and "current" in p:
                res = tools_rec.call("get_current_budget", mmmRequestId="default")
                answer = str(res)

            elif "forecast" in p:
                res = tools_rec.call("forecast_revenue")
                answer = str(res)

            elif "optimise" in p:
                b = tools_rec.call("get_current_budget", mmmRequestId="default")
                o1 = tools_rec.call("run_default_optimise")
                o2 = tools_rec.call("run_constrained_optimise")
                f = tools_rec.call("forecast_revenue")
                answer = str(f)

            else:
                answer = "I need clarification"

            return {
                "answer": answer,
                "trace": {
                    "tool_calls": tools_rec.calls,
                    "llm_calls": 0,
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "latency_s": time.time() - t0,
                    "asked_user": False,
                    "failed": False,
                },
            }

        except Exception:
            return {
                "answer": "FAILED",
                "trace": {
                    "tool_calls": tools_rec.calls,
                    "llm_calls": 0,
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "latency_s": time.time() - t0,
                    "asked_user": False,
                    "failed": True,
                },
            }