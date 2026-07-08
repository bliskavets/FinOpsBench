import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as _tool

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from the augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_fiscal_years,
    get_fiscal_year_id,
    get_unrecognized_tax_benefit_balance,
    get_effective_tax_rate_impact,
    compute_percentage,
    get_beginning_balance,      # distraction
    get_other_financial_metric, # distraction
)

# ---------------------------------------------------------------------------
# Wrap each callable so that the LLM can invoke it
# ---------------------------------------------------------------------------

@_tool
def list_available_fiscal_years_tool() -> List[int]:
    """Return all fiscal years that exist in the database.

    Returns:
        A list of years ordered ascending, e.g. ``[2014, 2015, 2016, 2017, 2018]``.
    """
    return list_available_fiscal_years()


@_tool
def get_fiscal_year_id_tool(year: int) -> int:
    """Return the internal database identifier for a fiscal year.

    Args:
        year: Calendar year, for example ``2017``.

    Returns:
        An integer ID used internally by the database (primary-key value).
    """
    return get_fiscal_year_id(year)


@_tool
def get_unrecognized_tax_benefit_balance_tool(
    fiscal_year_id: int,
    balance_type: str = "ending",
) -> float:
    """Return an unrecognised-tax-benefit balance.

    Args:
        fiscal_year_id: Internal ID obtained via ``get_fiscal_year_id_tool``.
        balance_type: Either ``"beginning"`` or ``"ending"`` (default ``"ending"``).

    Returns:
        Balance amount expressed in **millions** of USD.
    """
    return get_unrecognized_tax_benefit_balance(fiscal_year_id, balance_type)


@_tool
def get_effective_tax_rate_impact_tool(fiscal_year_id: int) -> float:
    """Return the amount that would affect the effective tax rate.

    Args:
        fiscal_year_id: Internal ID for the fiscal year of interest.

    Returns:
        Amount (millions of USD) of unrecognised tax benefits that would
        have affected the effective tax rate if recognised.
    """
    return get_effective_tax_rate_impact(fiscal_year_id)


@_tool
def compute_percentage_tool(part: float, whole: float, decimals: int = 1) -> float:
    """Compute ``part / whole × 100`` and round.

    Args:
        part: Numerator value.
        whole: Denominator value (must be non-zero).
        decimals: Number of decimal places to round to (default ``1``).

    Returns:
        The computed percentage rounded to the requested precision.
    """
    return compute_percentage(part, whole, decimals)

# ---------------------------- distraction tools ----------------------------

@_tool
def get_beginning_balance_tool(year: int) -> float:
    """Return the *beginning* balance of unrecognised tax benefits.

    Args:
        year: Fiscal year, e.g. ``2017``.

    Returns:
        Beginning balance (millions of USD). Not required for the main task.
    """
    return get_beginning_balance(year)


@_tool
def get_other_financial_metric_tool(year: int, metric_name: str) -> float:
    """Return assorted unrelated financial metrics (noise).

    Args:
        year: Fiscal year.
        metric_name: Name of the metric such as ``"cash_from_operations"``.

    Returns:
        Amount (millions of USD) for the requested metric.
    """
    return get_other_financial_metric(year, metric_name)

# ---------------------------------------------------------------------------
# Helper – build the agent wired to all tools
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent instance with all exposed tools."""

    tool_list = [
        list_available_fiscal_years_tool,
        get_fiscal_year_id_tool,
        get_unrecognized_tax_benefit_balance_tool,
        get_effective_tax_rate_impact_tool,
        compute_percentage_tool,
        # noise
        get_beginning_balance_tool,
        get_other_financial_metric_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_list,
        model=model,
        max_steps=12,
        verbosity_level=1,
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Run the LLM-powered finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for reasoning / tool call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI (or compatible) API key")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL, if any")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = result.output if hasattr(result, "output") else str(result)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer.strip())

    verbose_payload = {
        "output": final_answer.strip(),
        "messages": getattr(result, "messages", None),
        "tool_calls": getattr(result, "tool_calls", None),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str))


if __name__ == "__main__":
    main()
