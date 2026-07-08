import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency (available in the eval environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it with:  pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_calendar_years,
    list_option_types_for_year,
    fetch_metric,
    get_weighted_avg_price,
    get_total_shares,
    compute_average,
    get_intrinsic_value,
    list_metric_names,
)

###############################################################################
#  Wrap each helper in a Tool object so the LLM can call it                   #
###############################################################################


@_make_tool
def list_calendar_years_tool() -> List[int]:
    """Return every calendar year that exists in the option–metrics database.

    Returns:
        A list of calendar years sorted in ascending order (e.g. ``[2004, 2005, ...]``).
    """
    return list_calendar_years()


@_make_tool
def list_option_types_for_year_tool(year: int) -> List[str]:
    """List the distinct option categories recorded for one calendar year.

    Args:
        year: The calendar year for which option categories should be returned
              (for example ``2006``).
    Returns:
        A list of option category strings such as ``["exercisable", "outstanding"]``.
    """
    return list_option_types_for_year(year)


@_make_tool
def fetch_metric_tool(year: int, option_type: str, metric_name: str) -> float:
    """Fetch one numeric metric for a (year, option_type, metric_name) triple.

    Args:
        year:          Calendar year (e.g. ``2005``).
        option_type:   Option category, such as ``"exercisable"`` or ``"outstanding"``.
        metric_name:   The metric to retrieve, for example ``"weighted_avg_price"`` or
                       ``"shares"``.
    Returns:
        The value of the requested metric as a floating-point number.
    """
    return fetch_metric(year, option_type, metric_name)


@_make_tool
def get_weighted_avg_price_tool(year: int, option_type: str = "exercisable") -> float:
    """Return the weighted-average exercise price for the given year.

    Args:
        year:        Calendar year (e.g. ``2006``).
        option_type: Option category. Defaults to ``"exercisable"`` because the
                      target question relates to exercisable options.
    Returns:
        The weighted-average exercise price expressed in U.S. dollars.
    """
    return get_weighted_avg_price(year, option_type)


@_make_tool
def get_total_shares_tool(year: int, option_type: str = "exercisable") -> int:
    """Return the number of option shares for the specified year and category.

    Args:
        year:        Calendar year (e.g. ``2005``).
        option_type: Option category. Defaults to ``"exercisable"``.
    Returns:
        The number of option shares as an integer.
    """
    return get_total_shares(year, option_type)


@_make_tool
def compute_average_tool(values: List[float]) -> float:
    """Compute the arithmetic mean of a list of numbers (2-decimal rounding).

    Args:
        values: A list of numeric values (floats or ints).
    Returns:
        The average of the supplied numbers, rounded to two decimal places.
    """
    return compute_average(values)


# ---------------------------- Distractor tools ----------------------------- #

@_make_tool
def get_intrinsic_value_tool(year: int, option_type: str = "exercisable") -> float:
    """Return the intrinsic value metric.

    Args:
        year:        Calendar year.
        option_type: Option category. Defaults to ``"exercisable"``.
    Returns:
        Intrinsic value in U.S. dollars.  This is *not* required for answering
        the target question and exists mainly as a distractor.
    """
    return get_intrinsic_value(year, option_type)


@_make_tool
def list_metric_names_tool(year: int, option_type: str) -> List[str]:
    """Return all metric names available for a (year, option_type) combination.

    Args:
        year:        Calendar year.
        option_type: Option category string (e.g. ``"exercisable"``).
    Returns:
        A list of metric names, such as ``["shares", "weighted_avg_price"]``.
    """
    return list_metric_names(year, option_type)


###############################################################################
# Helper that constructs the ToolCallingAgent                                 #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a *smolagents* ``ToolCallingAgent`` wired to our tools.

    Args:
        model_name: Name of the chat-model (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key:    API key for the model provider (if applicable).
        api_base:   Alternate API base URL (optional).
    Returns:
        An initialised ``ToolCallingAgent`` instance ready to run.
    """

    tool_objects: List[Tool] = [
        list_calendar_years_tool,
        list_option_types_for_year_tool,
        fetch_metric_tool,
        get_weighted_avg_price_tool,
        get_total_shares_tool,
        compute_average_tool,
        get_intrinsic_value_tool,  # distractor
        list_metric_names_tool,    # distractor
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=12,
        return_full_result=True,
        verbosity_level=20,
    )
    return agent


###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for full run metadata")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="Model provider API key (if required)")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (optional)")

    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip() if hasattr(result, "output") else str(result).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": getattr(result, "messages", None),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
