import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# smolagents imports (provided by the execution environment)
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "This script requires the 'smolagents' package. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_years_with_reserve_data,
    get_components_for_year,
    is_component_included_in_gross,
    compute_sum,
    calculate_percentage_change,
    # --- distractors -------------------------------------------------------
    get_inflation_rate,
    get_gdp_value,
    get_reinsurance_receivable,
)

# ---------------------------------------------------------------------------
# smolagents tool wrappers
# ---------------------------------------------------------------------------


@_tool
def list_years_with_reserve_data_tool() -> List[int]:
    """Return the calendar years for which reserve-component data exists.

    Returns:
        List[int]: Sorted list of years, for example ``[2010, 2011, 2012]``.
    """

    return list_years_with_reserve_data()


@_tool
def get_components_for_year_tool(year: int) -> List[Tuple[str, float]]:  # noqa: D401
    """Retrieve reserve-component amounts for a specific calendar year.

    Args:
        year (int): Fiscal year of interest (e.g. ``2012``).

    Returns:
        List[Tuple[str, float]]: A list of ``(component_code, amount)`` pairs.
    """

    return get_components_for_year(year)


@_tool
def is_component_included_in_gross_tool(component_code: str) -> bool:  # noqa: D401
    """Indicate whether a component contributes to *gross* reserves.

    Args:
        component_code (str): Short code such as ``"IBNR"`` or ``"CEDING_CASE"``.

    Returns:
        bool: ``True`` if this component should be counted in gross reserves, otherwise ``False``.
    """

    return is_component_included_in_gross(component_code)


@_tool
def compute_sum_tool(values: List[float]) -> float:  # noqa: D401
    """Return the arithmetic sum of a list of numbers.

    Args:
        values (List[float]): Numeric values to be added.

    Returns:
        float: Sum of the supplied values.
    """

    return compute_sum(values)


@_tool
def calculate_percentage_change_tool(new_value: float, old_value: float) -> float:  # noqa: D401
    """Calculate percentage change from *old_value* to *new_value*.

    Args:
        new_value (float): Amount for the most recent period (numerator).
        old_value (float): Amount for the prior period (denominator).

    Returns:
        float: Percentage change expressed as ``(new − old) / old × 100``.
    """

    return calculate_percentage_change(new_value, old_value)

# ---------------- Distractor / non-essential tools -------------------------


@_tool
def get_inflation_rate_tool(year: int) -> float:  # noqa: D401
    """Return a synthetic inflation rate for the specified year (decoy helper).

    Args:
        year (int): Calendar year to query.

    Returns:
        float: Inflation rate in percent.
    """

    return get_inflation_rate(year)


@_tool
def get_gdp_value_tool(year: int) -> float:  # noqa: D401
    """Return a synthetic GDP value for the specified year (decoy helper).

    Args:
        year (int): Calendar year to query.

    Returns:
        float: GDP in billions of USD.
    """

    return get_gdp_value(year)


@_tool
def get_reinsurance_receivable_tool(year: int) -> float:  # noqa: D401
    """Return the reinsurance-receivable amount for the given year (decoy helper).

    Args:
        year (int): Calendar year to query.

    Returns:
        float: Reinsurance receivable expressed in millions of USD.
    """

    return get_reinsurance_receivable(year)


# ---------------------------------------------------------------------------
# Agent factory
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct a *ToolCallingAgent* wired to all tools defined above.

    Args:
        model_name (str): Chat-model identifier, e.g. ``"gpt-3.5-turbo-0613"``.
        api_key (Optional[str]): Provider API key, or ``None`` if env-configured.
        api_base (Optional[str]): Alternative API base URL, if required.

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """

    tools = [
        list_years_with_reserve_data_tool,
        get_components_for_year_tool,
        is_component_included_in_gross_tool,
        compute_sum_tool,
        calculate_percentage_change_tool,
        # --- distractors
        get_inflation_rate_tool,
        get_gdp_value_tool,
        get_reinsurance_receivable_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's full reasoning")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the chat-model provider")
    parser.add_argument("--api_base", default=None, help="Optional alternate API base URL")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    final_answer: str = agent_result.output.strip()
    verbose_payload = {
        "output": agent_result.output,
        "messages": agent_result.messages,
        "thoughts": getattr(agent_result, "thoughts", None),
    }

    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str, indent=2))


if __name__ == "__main__":
    main()