import argparse
import json
from pathlib import Path
from typing import List, Optional, Any

# ---------------------------------------------------------------------------
# Third-party imports – provided by the evaluation environment
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for agent execution. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from *our* augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_reporting_dates,
    get_latest_reporting_date,
    get_business_lines,
    get_vehicle_count,
    get_total_fleet_size,
    get_average_age,
)

###############################################################################
# Tool wrappers – exposed to the LLM via @tool                             ####
###############################################################################


@_make_tool
def list_all_reporting_dates_tool() -> List[str]:
    """Return every distinct reporting date available in the database."""

    return list_all_reporting_dates()


@_make_tool
def get_latest_reporting_date_tool() -> str:
    """Return the most recent reporting date in the database.

    This helper can be used to quickly learn what the newest snapshot is, but
    be aware that *newest* is not necessarily the date referenced in the
    narrative.
    """

    return get_latest_reporting_date()


@_make_tool
def get_business_lines_tool() -> List[str]:
    """Return the list of all business-line names present in the database."""

    return get_business_lines()


@_make_tool
def get_vehicle_count_tool(line_of_business: str, reporting_date: str) -> int:
    """Return the vehicle count for a given business line on a specific date.

    Args:
        line_of_business: Business-line name such as "residential" or
            "commercial" (case-insensitive).
        reporting_date: Snapshot date in ISO format (e.g. "2014-12-31").

    Returns:
        The number of vehicles that belong to *line_of_business* as of
        *reporting_date*.
    """

    return get_vehicle_count(line_of_business, reporting_date)


@_make_tool
def get_total_fleet_size_tool(reporting_date: str) -> int:
    """Return the *total* fleet size on the specified reporting date.

    Args:
        reporting_date: Snapshot date in ISO format (e.g. "2014-12-31").

    Returns:
        The sum of vehicles across all business lines for that date.
    """

    return get_total_fleet_size(reporting_date)


@_make_tool
def get_average_age_tool(line_of_business: str, reporting_date: str) -> float:
    """Return the average vehicle age for the given inputs.

    Args:
        line_of_business: Business-line name (e.g. "industrial").
        reporting_date: Snapshot date in ISO format.

    Returns:
        Average age of vehicles in *years* (floating-point).
    """

    return get_average_age(line_of_business, reporting_date)


###############################################################################
# Agent factory                                                            ####
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a *smolagents* ToolCallingAgent wired to our tools."""

    tool_registry = [
        list_all_reporting_dates_tool,
        get_latest_reporting_date_tool,
        get_business_lines_tool,
        get_vehicle_count_tool,
        get_total_fleet_size_tool,
        get_average_age_tool,  # deliberately provided even though not required
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_registry,
        model=llm,
        max_steps=12,           # generous limit for multi-hop reasoning
        verbosity_level=20,     # include chain-of-thought in verbose output
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point                                                          ####
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM-powered agent and persist its answer + full reasoning trace."""

    parser = argparse.ArgumentParser(description="Execute the fleet-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var OPENAI_API_KEY also honoured)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL, if any")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run the agent -------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist artefacts -----------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Dump verbose info (messages, tool calls, etc.) for debugging.
    verbose_payload: dict[str, Any] = {
        "final_answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()