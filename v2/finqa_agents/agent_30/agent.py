import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # decorator to expose a fn as a tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – evaluation env should provide it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our *augmented* toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    list_receivable_components,
    get_receivable_component_amount,
    compute_sum,
    calculate_percentage_change,
    list_available_currencies,
    get_fx_rate,
)

###############################################################################
# 1️⃣  Wrap Python functions with @tool so the LLM can invoke them.
###############################################################################

@_make_tool
def list_available_years_tool() -> List[int]:
    """Return every fiscal year for which **any** trade-receivable component
    exists in the database.

    Returns:
        list[int]: Ascending list of fiscal years, e.g. ``[2014, 2015, 2016]``.
    """
    return list_available_years()


@_make_tool
def list_receivable_components_tool(year: int) -> List[str]:
    """List the receivable *components* that exist for a given fiscal year.

    Args:
        year (int): Fiscal year of interest (e.g. ``2016``).

    Returns:
        list[str]: Alphabetically-sorted component names such as
        ``["allowance", "billed", "unbilled"]``.
    """
    return list_receivable_components(year)


@_make_tool
def get_receivable_component_amount_tool(year: int, component: str) -> float:
    """Fetch the dollar amount for **one** receivable *component* in a given year.

    Args:
        year (int): Fiscal year (e.g. ``2015``).
        component (str): Component name – e.g. ``"billed"`` or ``"unbilled"``.

    Returns:
        float: Amount in *millions* of USD.
    """
    return get_receivable_component_amount(year, component)


@_make_tool
def compute_sum_tool(values: List[float]) -> float:
    """Return the arithmetic sum of a list of numbers.

    Args:
        values (list[float]): Numeric values to be added.

    Returns:
        float: The sum of *values*.
    """
    return compute_sum(values)


@_make_tool
def calculate_percentage_change_tool(current_value: float, prior_value: float) -> float:
    """Compute the percentage change between two values using the formula
    ``(current − prior) / prior × 100``.

    Args:
        current_value (float): The more recent figure.
        prior_value (float): The comparison (earlier) figure.

    Returns:
        float: Percentage change (can be negative).
    """
    return calculate_percentage_change(current_value, prior_value)


# ----------------------------- Distractor tools -----------------------------

@_make_tool
def list_available_currencies_tool() -> List[str]:
    """Return ISO currency codes for which FX rates are stored (not required for
    the main task).

    Returns:
        list[str]: Currency codes, e.g. ``["EUR", "GBP", "JPY"]``.
    """
    return list_available_currencies()


@_make_tool
def get_fx_rate_tool(currency: str, year: int) -> float:
    """Retrieve an exchange-rate figure (currency → USD) for a given year.  This
    is a *distractor* tool for the current QA task.

    Args:
        currency (str): ISO currency code (e.g. ``"EUR"``).
        year (int): Fiscal year (e.g. ``2016``).

    Returns:
        float: Exchange-rate value.
    """
    return get_fx_rate(currency, year)

###############################################################################
# 2️⃣  Helper to build the ToolCallingAgent object
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to the finance-domain tools.

    Args:
        model_name (str): Chat-model identifier (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key (str | None): API key for the provider (or ``None`` if set via
            environment variable).
        api_base (str | None): Optional custom API base URL.

    Returns:
        ToolCallingAgent: Configured agent ready for ``.run()``.
    """
    tool_objects = [
        list_available_years_tool,
        list_receivable_components_tool,
        get_receivable_component_amount_tool,
        compute_sum_tool,
        calculate_percentage_change_tool,
        list_available_currencies_tool,  # distractor
        get_fx_rate_tool,                # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# 3️⃣  CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the supplied system-prompt file and store results."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to store the agent's full reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ---------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ---------------------------------------------------------------------
    # 2️⃣  Build & run agent
    # ---------------------------------------------------------------------
    agent = _build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = str(result.output).strip()
    verbose_payload = {
        "answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }

    # ---------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer + "\n", encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
