import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

from smolagents.models import OpenAIModel

try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _mk_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic imported from our augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_active_plans_by_scope,
    get_expected_return_range_for_plan,
    compute_min_low_max_high,
    compute_average_rate,
    # noise / distractor tools
    get_currency_rate,
    get_plan_country,
)

# ---------------------------------------------------------------------------
# Tool wrappers – the decorator converts them into JSON-schema definitions
# ---------------------------------------------------------------------------


@_mk_tool
def list_active_plans_by_scope_tool(scope_name: str) -> List[Tuple[int, str]]:
    """Return all *active* pension plans that belong to a given scope.

    Args:
        scope_name (str): The scope name (for example, "International" or "US Qualified").

    Returns:
        List[Tuple[int, str]]: ``(plan_id, plan_name)`` pairs sorted alphabetically.
    """
    return list_active_plans_by_scope(scope_name)


@_mk_tool
def get_expected_return_range_for_plan_tool(plan_id: int, fiscal_year: int) -> Tuple[float, float]:
    """Retrieve the expected return range for a single plan and fiscal year.

    Args:
        plan_id (int): Internal identifier of the pension plan.
        fiscal_year (int): Fiscal year of interest, e.g. ``2013``.

    Returns:
        Tuple[float, float]: ``(low_rate, high_rate)`` where the numbers are percentages.
    """
    return get_expected_return_range_for_plan(plan_id, fiscal_year)


@_mk_tool
def compute_min_low_max_high_tool(low_rates: List[float], high_rates: List[float]) -> Tuple[float, float]:
    """Collapse several ranges to a single minimum-low / maximum-high pair.

    Args:
        low_rates (List[float]): A list containing the lower-bound rate from each range.
        high_rates (List[float]): A list containing the upper-bound rate from each range. Must be the same length as *low_rates*.

    Returns:
        Tuple[float, float]: ``(min_low, max_high)`` across the provided inputs.
    """
    if len(low_rates) != len(high_rates):
        raise ValueError("low_rates and high_rates must be the same length.")
    paired_ranges = list(zip(low_rates, high_rates))
    return compute_min_low_max_high(paired_ranges)


@_mk_tool
def compute_average_rate_tool(low_rate: float, high_rate: float) -> str:
    """Compute the arithmetic mean of two rates and format as a percent string.

    Args:
        low_rate (float): Lower-bound rate, e.g. ``2.25``.
        high_rate (float): Upper-bound rate, e.g. ``7.00``.

    Returns:
        str: The average, rounded to two decimals and suffixed with ``%`` (e.g. ``"4.62%"``).
    """
    return compute_average_rate(low_rate, high_rate)

# ---------------------------------------------------------------------------
# Supplementary / distractor tools -----------------------------------------
# ---------------------------------------------------------------------------


@_mk_tool
def get_currency_rate_tool(currency: str, year: int) -> float:
    """Return an average FX conversion rate (included mainly as noise).

    Args:
        currency (str): ISO currency code, for example ``"EUR"`` or ``"JPY"``.
        year (int): The calendar year of interest, e.g. ``2013``.

    Returns:
        float: Average conversion rate of the specified currency against USD for the given year.
    """
    return get_currency_rate(currency, year)


@_mk_tool
def get_plan_country_tool(plan_id: int) -> str:
    """Return the ISO-3166 country code for an international pension plan.

    Args:
        plan_id (int): Internal identifier of the pension plan.

    Returns:
        str: Two-letter ISO country code associated with the plan (for example, ``"DE"``).
    """
    return get_plan_country(plan_id)


# ---------------------------------------------------------------------------
# Helper – build ToolCallingAgent
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Assemble a ToolCallingAgent wired to our tool set."""

    tool_objects = [
        list_active_plans_by_scope_tool,
        get_expected_return_range_for_plan_tool,
        compute_min_low_max_high_tool,
        compute_average_rate_tool,
        # noise tools
        get_currency_rate_tool,
        get_plan_country_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the pension-rate QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning / tool-call transcript will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model provider")
    parser.add_argument("--api_base", default=None, help="Optional alternative API base URL")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and execute the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output if hasattr(result, "output") else str(result)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer.strip(), encoding="utf-8")

    verbose_trace = {
        "output": final_answer.strip(),
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in getattr(result, "messages", [])],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_trace, indent=2))


if __name__ == "__main__":
    main()
