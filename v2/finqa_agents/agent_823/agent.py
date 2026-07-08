import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# Third-party (provided by evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package must be installed in the execution "
        "environment.  Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain specific Python functions (our augmented tool-layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_plan_names,
    list_years_for_plan_category,
    fetch_trend_rate,
    calculate_percentage_point_difference,
    list_available_indicators,
    get_indicator_value,
)

###############################################################################
# Wrap each callable in a smolagents Tool with a *fully-specified* docstring
###############################################################################

@_make_tool
def list_all_plan_names_tool() -> List[str]:
    """Return every benefit-plan name stored in the database."""
    return list_all_plan_names()


@_make_tool
def list_years_for_plan_category_tool(plan_name: str, category_name: str) -> List[int]:
    """Return the calendar years that have data for the specified combination.

    Args:
        plan_name: Exact plan label as it appears in the Plans table (e.g. ``"U.S. Retiree"``).
        category_name: Rate category label (e.g. ``"next_year"``).

    Returns:
        A sorted list of integers, each the calendar year that contains an
        entry matching *(plan_name, category_name)* in the TrendRates table.
    """
    return list_years_for_plan_category(plan_name, category_name)


@_make_tool
def fetch_trend_rate_tool(plan_name: str, category_name: str, year: int) -> float:
    """Retrieve an individual trend-rate value.

    Args:
        plan_name: Plan label (such as ``"U.S. Retiree"``).
        category_name: Rate category (such as ``"next_year"``).
        year: Calendar year whose value should be fetched (e.g. ``2017``).

    Returns:
        The numeric trend rate (``7.5`` represents **7.50 %**).
    """
    return fetch_trend_rate(plan_name, category_name, year)


@_make_tool
def calculate_percentage_point_difference_tool(later_rate: float, earlier_rate: float) -> float:
    """Compute a percentage-point delta.

    Args:
        later_rate: Rate for the more recent year (e.g. ``7.5``).
        earlier_rate: Rate for the earlier year (e.g. ``6.75``).

    Returns:
        ``later_rate − earlier_rate`` rounded to two decimals.
    """
    return calculate_percentage_point_difference(later_rate, earlier_rate)

###############################################################################
# Distraction / supplementary tools (not required for the optimal chain)
###############################################################################

@_make_tool
def list_available_indicators_tool() -> List[str]:
    """List the macro-economic indicators present in the database."""
    return list_available_indicators()


@_make_tool
def get_indicator_value_tool(year: int, indicator: str) -> float:
    """Return a macro-economic indicator’s value.

    Args:
        year: Calendar year (e.g. ``2019``).
        indicator: Indicator label (e.g. ``"CPI"``).

    Returns:
        Numeric value for the requested indicator / year pair.
    """
    return get_indicator_value(year, indicator)


# ---------------------------------------------------------------------------
# Helper to assemble the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str = "gpt-3.5-turbo-0613", api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate and return a smolagents *ToolCallingAgent* wired to the tools."""

    tools = [
        list_all_plan_names_tool,
        list_years_for_plan_category_tool,
        fetch_trend_rate_tool,
        calculate_percentage_point_difference_tool,
        # Decoys
        list_available_indicators_tool,
        get_indicator_value_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,          # generous but bounded
        verbosity_level=20,    # include tool-call traces in verbose output
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI wrapper
    """Run the LLM agent on the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning & tool history.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier for the backend API.")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model backend.")
    parser.add_argument("--api_base", default=None, help="Optional alternative base URL for the API.")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # 3️⃣  Run agent on the prompt
    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # 4️⃣  Persist results
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
