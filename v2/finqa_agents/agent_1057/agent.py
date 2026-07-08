import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific callable helpers imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_countries_by_continent,
    get_doors_for_country,
    get_total_worldwide_doors,
    list_distractor_countries,
    get_metric_for_country,
    list_available_metrics,
)

# ---------------------------------------------------------------------------
# ʟʟᴍ-exposed TOOL WRAPPERS.
# Every wrapper MUST have a fully-specified Google-style docstring so that the
# `smolagents` JSON-schema generator can succeed.
# ---------------------------------------------------------------------------

@_make_tool
def list_countries_by_continent_tool(continent_keyword: str, primary_only: bool = True) -> List[str]:
    """Return country names whose *continent* matches *continent_keyword*.

    Args:
        continent_keyword: Name (or substring) of the continent, e.g. "Europe".
        primary_only: When ``True`` (default) countries that are *outside* the
            company’s primary disclosure are filtered out.

    Returns:
        A sorted list of matching country names.
    """
    return list_countries_by_continent(continent_keyword, primary_only=primary_only)


@_make_tool
def get_doors_for_country_tool(as_of_date: str, country_name: str) -> int:
    """Return the door count for one country on a specific date.

    Args:
        as_of_date: Date string in ``YYYY-MM-DD`` format (e.g. "2016-04-02").
        country_name: Full country name (case-insensitive).

    Returns:
        The integer number of doors for *country_name* on *as_of_date*.
    """
    return get_doors_for_country(as_of_date, country_name)


@_make_tool
def get_total_worldwide_doors_tool(as_of_date: str, primary_only: bool = True) -> int:
    """Return the worldwide door total for a given date.

    Args:
        as_of_date: Date string in ``YYYY-MM-DD`` format.
        primary_only: When ``True`` (default) countries that are outside the
            official disclosure are excluded from the aggregation.

    Returns:
        An integer representing the total door count worldwide.
    """
    return get_total_worldwide_doors(as_of_date, primary_only=primary_only)


@_make_tool
def list_distractor_countries_tool() -> List[str]:
    """List country names that are *not* part of the primary disclosure.

    Returns:
        A sorted list of country names that serve as potential distractions.
    """
    return list_distractor_countries()


@_make_tool
def get_metric_for_country_tool(as_of_date: str, country_name: str, metric: str) -> int:
    """Generic accessor for any metric stored in the database.

    Args:
        as_of_date: Date string in ``YYYY-MM-DD`` format (e.g. "2016-04-02").
        country_name: Full country name whose metric is requested.
        metric: Metric name such as ``"doors"`` or ``"sales_usd_millions"``.

    Returns:
        The integer value of the requested *metric* for *country_name* on
        *as_of_date*.
    """
    return get_metric_for_country(as_of_date, country_name, metric)


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return the distinct set of metric names stored in the database.

    Returns:
        A sorted list of metric names (strings).
    """
    return list_available_metrics()


# ---------------------------------------------------------------------------
# AGENT FACTORY
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to every public tool wrapper."""

    tool_objects = [
        list_countries_by_continent_tool,
        get_doors_for_country_tool,
        get_total_worldwide_doors_tool,
        list_distractor_countries_tool,
        get_metric_for_country_tool,
        list_available_metrics_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # high verbosity so that reasoning steps are captured
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI ENTRY-POINT
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent on the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the wholesale-doors QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store the verbose reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the API endpoint")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
