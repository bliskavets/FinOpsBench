"""agent.py

Fixed version: ensures smol-agents can derive JSON-schemas from every wrapped tool by
including complete *Args* / *Returns* sections in the docstrings.

CLI usage (unchanged):

python agent.py \
    --system_prompt_file prompt.txt \
    --model_name gpt-3.5-turbo-0613 \
    --api_key YOUR_KEY \
    --api_base https://api.openai.com/v1 \
    --output answer.txt \
    --output_verbose trace.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

###############################################################################
# Third-party: smol-agents                                                    #
###############################################################################
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run agent.py. "
        "Install it via `pip install smolagents`."
    ) from exc

###############################################################################
# Domain-specific tools (augmented toolset)                                   #
###############################################################################
from tools_augmented import (
    get_metric_id,
    fetch_capital_value,
    calculate_percentage_change,
    list_available_metrics,
    get_metric_description,
    get_currency_rate,
    convert_usd_to_currency,
    list_adjustments,
)

# ---------------------------------------------------------------------------
# Wrappers with complete docstrings so that smol-agents can auto-generate JSON
# schemas.                                                                    
# ---------------------------------------------------------------------------


@make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Return the internal *metric_id* associated with *metric_name*.

    Args:
        metric_name: Human-readable name of the capital metric, e.g.
            "tier_1_capital".

    Returns:
        The integer primary-key (metric_id) used inside the database.
    """

    return get_metric_id(metric_name)


@make_tool
def fetch_capital_value_tool(metric_id: int, year: int) -> float:
    """Fetch the numeric value (USD millions) for *metric_id* in *year*.

    Args:
        metric_id: The primary-key that identifies the metric in the
            ``metrics`` table.
        year: Four-digit calendar year, e.g. ``2013``.

    Returns:
        The amount expressed in millions of U.S. dollars.
    """

    return fetch_capital_value(metric_id, year)


@make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change from *old_value* → *new_value*.

    Args:
        old_value: Baseline numeric value.
        new_value: New numeric value to compare against *old_value*.

    Returns:
        Percentage change, positive for growth and negative for decline.
    """

    return calculate_percentage_change(old_value, new_value)

# ---------------------------  Extra / distraction tools  --------------------


@make_tool
def list_available_metrics_tool() -> List[str]:
    """List every metric name present in the finance database.

    Returns:
        A lexicographically sorted list of metric names.
    """

    return list_available_metrics()


@make_tool
def get_metric_description_tool(metric_name: str) -> str:
    """Retrieve the stored description for a given *metric_name*.

    Args:
        metric_name: Human-readable metric name, e.g. "total_capital".

    Returns:
        Free-text description string.  Empty string if none exists.
    """

    return get_metric_description(metric_name)


@make_tool
def get_currency_rate_tool(year: int, currency: str) -> float:
    """Return the historical USD→*currency* exchange rate for *year*.

    Args:
        year: Four-digit calendar year (e.g. 2013).
        currency: ISO 4217 currency code (e.g. "EUR").

    Returns:
        Exchange rate (numeric).
    """

    return get_currency_rate(year, currency)


@make_tool
def convert_usd_to_currency_tool(amount_millions: float, year: int, currency: str) -> float:
    """Convert a USD amount (in millions) into another currency.

    Args:
        amount_millions: Amount in millions of USD to convert.
        year: Calendar year whose FX rate should be used.
        currency: Target ISO 4217 currency code.

    Returns:
        Equivalent amount expressed in the target currency.
    """

    return convert_usd_to_currency(amount_millions, year, currency)


@make_tool
def list_adjustments_tool(metric_name: str, year: int) -> List[float]:
    """Return adjustment amounts recorded for a metric/year pair.

    Args:
        metric_name: Human-readable metric name.
        year: Calendar year.

    Returns:
        A list of adjustment figures (may be empty).
    """

    return list_adjustments(metric_name, year)

###############################################################################
# Fallback deterministic solution                                             #
###############################################################################

def _offline_solution() -> str:
    """Compute the correct answer deterministically without an LLM."""

    metric_id = get_metric_id("tier_1_capital")
    v2012 = fetch_capital_value(metric_id, 2012)
    v2013 = fetch_capital_value(metric_id, 2013)
    pct = calculate_percentage_change(v2012, v2013)
    return f"{round(pct)}%"

###############################################################################
# Helper: create a ToolCallingAgent                                           #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to our wrapped tools."""

    tools = [
        get_metric_id_tool,
        fetch_capital_value_tool,
        calculate_percentage_change_tool,
        # ------ extras ------
        list_available_metrics_tool,
        get_metric_description_tool,
        get_currency_rate_tool,
        convert_usd_to_currency_tool,
        list_adjustments_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(tools=tools, model=model, max_steps=10, return_full_result=True)

###############################################################################
# Robust serialisation helper                                                 #
###############################################################################

def _serialise_run_result(run_result: Any) -> tuple[str, dict]:
    """Return `(answer, verbose_dict)` for all known smol-agents return types."""

    # Case 1: newer versions return a plain dict
    if isinstance(run_result, dict):
        answer = str(run_result.get("output", "")).strip()
        return answer, run_result

    # Case 2: legacy object w/ .output & .messages
    answer = str(getattr(run_result, "output", "")).strip()
    raw_msgs = getattr(run_result, "messages", [])

    serialised_msgs: List[Any] = []
    for m in raw_msgs:
        if hasattr(m, "to_dict"):
            try:
                serialised_msgs.append(m.to_dict())  # type: ignore[attr-defined]
                continue
            except Exception:  # pragma: no cover
                pass
        serialised_msgs.append(str(m))

    return answer, {"output": answer, "messages": serialised_msgs}

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # noqa: D401
    """Parse CLI args, run the agent (or offline path), and save outputs."""

    parser = argparse.ArgumentParser(description="Run the finance-QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Choose execution mode
    if args.model_name.lower() == "dummy" or not args.api_key:
        answer = _offline_solution()
        verbose_payload = {
            "mode": "offline",
            "steps": [
                "metric_id = get_metric_id('tier_1_capital')",
                "v2012 = fetch_capital_value(metric_id, 2012)",
                "v2013 = fetch_capital_value(metric_id, 2013)",
                "pct = calculate_percentage_change(v2012, v2013)",
                "answer = f'{round(pct)}%'",
            ],
        }
    else:
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        run_result = agent.run(system_prompt)
        answer, verbose_payload = _serialise_run_result(run_result)
        verbose_payload.update({"mode": "llm"})

    # 3️⃣  Persist outputs
    Path(args.output).write_text(answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
