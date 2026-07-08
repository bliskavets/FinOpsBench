"""agent.py – fixed v2

This version patches the docstrings of the wrapped tool functions so that
`smolagents` can successfully build JSON-schemas for the arguments.  All
functions now contain explicit *Args* / *Returns* sections.

CLI flags remain exactly as specified by the evaluation harness:

    --system_prompt_file   path to the system-prompt text file
    --model_name           chat-model name or the sentinel 'offline_deterministic'
    --api_key              provider API-key (optional)
    --api_base             provider base-URL (optional)
    --output               where to write the agent's final answer
    --output_verbose       where to write a JSON with reasoning / tool trace

Usage example (deterministic, no external LLM):

    python agent.py \
        --system_prompt_file agent_system_prompt.txt \
        --model_name offline_deterministic \
        --output answer.txt \
        --output_verbose run.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Third-party – `smolagents`
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _tool  # noqa: N812
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel  # noqa: N812
except ImportError as exc:  # pragma: no cover – installed in evaluation env
    raise ImportError(
        "The 'smolagents' library is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool layer (augmented DB)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_years_with_financial_data,
    list_components_for_year,
    get_component_amount,
    compute_percent_change,
    get_random_component_amount,
)

# ==========================================================================
# 1️⃣  Wrap raw callables into `smolagents` Tool objects
# ==========================================================================


@_tool
def list_years_with_financial_data_tool() -> List[int]:
    """Return every fiscal year that has *any* financial data stored.

    Returns:
        A list of fiscal years sorted in ascending order.
    """

    return list_years_with_financial_data()


@_tool
def list_components_for_year_tool(year: int) -> List[str]:
    """List all component names recorded for a given fiscal year.

    Args:
        year: Fiscal year (e.g., 2015).
    Returns:
        A list of component names such as ``["net_revenue", "tax_expense", …]``.
    """

    return list_components_for_year(year)


@_tool
def get_component_amount_tool(year: int, component: str) -> float:
    """Return the monetary amount (in millions USD) for *component* in *year*.

    Args:
        year: Fiscal year (e.g., 2016).
        component: Component identifier (e.g., ``"net_revenue"``).
    Returns:
        The amount expressed in **millions of dollars**.
    """

    return get_component_amount(year, component)


@_tool
def compute_percent_change_tool(old_value: float, new_value: float, rounding: int | None = 2) -> float:
    """Compute 100×(new−old)/old rounded to *rounding* decimal places.

    Args:
        old_value: Baseline value.
        new_value: New/current value.
        rounding: Number of decimals to round to (default **2**).
    Returns:
        The percent change rounded to the requested precision.
    """

    rounding = 2 if rounding is None else int(rounding)
    return compute_percent_change(old_value, new_value, rounding)


@_tool
def get_random_component_amount_tool(year: int) -> float:
    """Return the amount of an arbitrary component for *year* (distractor).

    Args:
        year: Fiscal year from which to fetch a random component amount.
    Returns:
        Monetary amount (millions) of a randomly chosen component.
    """

    return get_random_component_amount(year)


# ---------------------------------------------------------------------------
# 2️⃣  Deterministic fall-back (no external LLM)
# ---------------------------------------------------------------------------

def _deterministic_solution() -> str:
    """Pure-Python solution used when --model_name==offline_deterministic."""

    base, current = 2015, 2016
    target_component = "net_revenue"

    # Sanity-check years exist
    years = set(list_years_with_financial_data())
    if {base, current} - years:
        raise RuntimeError("Required fiscal years missing from DB")

    amounts: Dict[int, float] = {}
    for yr in (base, current):
        if target_component not in list_components_for_year(yr):
            raise RuntimeError(f"{target_component!r} missing for year {yr}")
        amounts[yr] = get_component_amount(yr, target_component)

    pct = compute_percent_change(amounts[base], amounts[current], rounding=2)
    return f"{pct:.2f}%"


# ---------------------------------------------------------------------------
# 3️⃣  Build a ToolCallingAgent for real LLMs
# ---------------------------------------------------------------------------

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    tools = [
        list_years_with_financial_data_tool,
        list_components_for_year_tool,
        get_component_amount_tool,
        compute_percent_change_tool,
        get_random_component_amount_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(tools=tools, model=model, max_steps=12, return_full_result=True, verbosity_level=20)


# ---------------------------------------------------------------------------
# 4️⃣  Helper: make objects JSON-serialisable
# ---------------------------------------------------------------------------

def _make_json_serialisable(obj: Any) -> Any:  # noqa: ANN401
    """Recursively convert *obj* into JSON-serialisable primitives."""

    if isinstance(obj, (str, int, float, bool)) or obj is None:
        return obj
    if isinstance(obj, dict):
        return {k: _make_json_serialisable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [_make_json_serialisable(x) for x in obj]
    # Fallback – string representation for unsupported types
    return str(obj)


# ---------------------------------------------------------------------------
# 5️⃣  Run agent (importable helper)
# ---------------------------------------------------------------------------

def run_agent(system_prompt: str, *, model_name: str = "offline_deterministic", api_key: Optional[str] = None, api_base: Optional[str] = None) -> Dict[str, Any]:
    """Execute either the deterministic path or the LLM agent."""

    if model_name == "offline_deterministic":
        answer = _deterministic_solution()
        trace: List[Dict[str, str]] = [
            {"type": "deterministic", "detail": "Computed answer without external LLM"}
        ]
        return {"answer": answer, "trace": trace}

    agent = _build_llm_agent(model_name=model_name, api_key=api_key, api_base=api_base)
    result = agent.run(system_prompt)

    return {
        "answer": str(result.output).strip(),
        "trace": _make_json_serialisable(result.messages),
    }


# ---------------------------------------------------------------------------
# 6️⃣  CLI entry-point – used by evaluation harness
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – script style
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--model_name", default="offline_deterministic", help="Chat model name or 'offline_deterministic'")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Base URL for the model provider")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file storing reasoning / tool-call trace")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Run agent
    result = run_agent(
        system_prompt,
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result["answer"], encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(_make_json_serialisable(result), indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
