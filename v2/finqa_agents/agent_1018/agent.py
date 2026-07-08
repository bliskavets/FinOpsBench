import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict

# ---------------------------------------------------------------------------
# External dependency : smolagents ------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation infra expected to have it
    raise ImportError(
        "The 'smolagents' package must be installed in the execution environment."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolset -----------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_active_plans as _list_active_plans,
    get_assumption_value_for_year as _get_assumption_value_for_year,
    calculate_percentage_change as _calculate_percentage_change,
    format_percentage as _format_percentage,
    get_macro_economic_metrics as _get_macro_economic_metrics,
    get_yield as _get_yield,
)

###############################################################################
# Wrappers that expose Python functions as *LLM-callable* tools  -------------
###############################################################################

@_make_tool
def list_active_plans() -> List[Dict]:
    """Return basic information for all *active* retirement plans.

    Returns:
        List[Dict]: One dictionary per plan with keys ``plan_id``,
        ``plan_type`` and ``category``.
    """
    return _list_active_plans()


@_make_tool
def get_assumption_value_for_year(plan_id: int, assumption_type: str, year: int) -> float:
    """Retrieve a numeric assumption (e.g., discount rate) for a given plan & year.

    Args:
        plan_id (int): The identifier of the retirement plan as returned by
            :pyfunc:`list_active_plans`.
        assumption_type (str): Kind of assumption (for this task ``"discount_rate"``).
        year (int): Calendar year (e.g., 2011).

    Returns:
        float: The assumption value expressed in percent.
    """
    return _get_assumption_value_for_year(plan_id, assumption_type, year)


@_make_tool
def calculate_percentage_change(new_value: float, old_value: float) -> float:
    """Calculate the percentage change between two numerical values.

    Args:
        new_value (float): The more recent / new value (numerator).
        old_value (float): The earlier / baseline value (denominator).

    Returns:
        float: The percentage change computed as ``((new − old) / old) × 100``.
        A decrease will produce a negative value.
    """
    return _calculate_percentage_change(new_value, old_value)


@_make_tool
def format_percentage(value: float, decimals: int = 1) -> str:
    """Render a float as a human-readable percentage string.

    Args:
        value (float): Numeric value to format (e.g., ``-10.416``).
        decimals (int, optional): Number of digits *after* the decimal point
            to include. Defaults to ``1``.

    Returns:
        str: Formatted percentage like ``"-10.4%"``.
    """
    return _format_percentage(value, decimals)

###############################################################################
# Additional, non-essential (distractor) tools -------------------------------
###############################################################################

@_make_tool
def get_macro_economic_metrics(year: int, scenario: str = "baseline") -> Dict:
    """Return synthetic macro-economic statistics for the specified year.

    Args:
        year (int): Calendar year of interest.
        scenario (str, optional): Scenario label (default ``"baseline"``).

    Returns:
        Dict: Mapping with keys ``gdp_growth``, ``inflation`` and ``unemployment``.
    """
    return _get_macro_economic_metrics(year, scenario)


@_make_tool
def get_yield(date_str: str, tenor_years: int) -> float:
    """Fetch a synthetic Treasury yield for a given date/tenor combination.

    Args:
        date_str (str): Date formatted as ``YYYY-MM-DD``.
        tenor_years (int): The tenor in whole years (e.g., ``10``).

    Returns:
        float: Yield expressed in percent.
    """
    return _get_yield(date_str, tenor_years)

# ---------------------------------------------------------------------------
# Helper that instantiates a ToolCallingAgent --------------------------------
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create the *smolagents* ``ToolCallingAgent`` with all registered tools."""

    tool_objects: List[Tool] = [
        list_active_plans,
        get_assumption_value_for_year,
        calculate_percentage_change,
        format_percentage,
        get_macro_economic_metrics,  # decoy
        get_yield,                   # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=10,
        return_full_result=True,
    )
    return agent

# ---------------------------------------------------------------------------
# Command-line interface ------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the finance-Q&A agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="File to write the full reasoning / trace as JSON")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL, if any")
    args = parser.parse_args()

    # 1️⃣  Load system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent --------------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist results ----------------------------------------------------
    Path(args.output).write_text(final_answer)

    trace_payload = {
        "answer": final_answer,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(trace_payload, indent=2))


if __name__ == "__main__":
    main()