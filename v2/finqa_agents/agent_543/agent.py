import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents (must exist in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – expected to be present
    raise ImportError(
        "The 'smolagents' package is required but not installed.\n"
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from *our* augmented tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_group_names,
    search_group_by_alias,
    list_metric_names_for_group_year,
    get_metric_value,
    convert_cumulative_index_to_total_return,
    pretty_format_number,
    get_dividend_yield,
    list_years_with_data_for_group,
)

###############################################################################
# Tool wrappers – every helper function is exposed to the LLM through a thin  #
# wrapper decorated with `@tool`.  Docstrings follow the **Google style** so   #
# that smolagents can auto-generate valid JSON schemas for tool calls.        #
###############################################################################


@_make_tool
def list_all_group_names_tool() -> List[str]:
    """Return the canonical names of every investment group stored in the DB.

    Returns:
        List[str]: Alphabetically sorted list of canonical group names.
    """

    return list_all_group_names()


@_make_tool
def search_group_by_alias_tool(alias: str) -> str:
    """Resolve an *alias* to the canonical investment-group name.

    Args:
        alias: Any alternative spelling such as "s and p 500".

    Returns:
        str: Canonical investment-group name (e.g., "s&p 500").
    """

    return search_group_by_alias(alias)


@_make_tool
def list_metric_names_for_group_year_tool(group_name: str, year: int) -> List[str]:
    """List all metric identifiers that exist for *group_name* and *year*.

    Args:
        group_name: Canonical investment-group name (e.g., "s&p 500").
        year: Calendar year (e.g., 2012).

    Returns:
        List[str]: Sorted list of metric identifiers such as
            ["cum_return_base100", "dividend_yield"].
    """

    return list_metric_names_for_group_year(group_name, year)


@_make_tool
def get_metric_value_tool(group_name: str, year: int, metric_name: str) -> float:
    """Fetch the value of a metric for a specific investment group & year.

    Args:
        group_name: Canonical investment-group name.
        year: Calendar year of interest.
        metric_name: Metric identifier such as "cum_return_base100".

    Returns:
        float: Numeric metric value.
    """

    return get_metric_value(group_name, year, metric_name)


@_make_tool
def convert_cumulative_index_to_total_return_tool(cumulative_value: float) -> float:
    """Translate a *base-100* cumulative index into *percentage* total return.

    Args:
        cumulative_value: Cumulative index value where 100 equals the 2011 base.

    Returns:
        float: Total return expressed as percentage points above the 2011 base.
    """

    return convert_cumulative_index_to_total_return(cumulative_value)


@_make_tool
def pretty_format_number_tool(value: float) -> str:
    """Nicely format a floating-point number.

    Trailing zeros and any dangling decimal point are stripped.

    Args:
        value: Numeric value to format.

    Returns:
        str: Human-friendly representation (e.g., 5.40 → "5.4").
    """

    return pretty_format_number(value)


###############################################################################
# Decoy / supplementary tools – NOT required for the optimal solution        #
###############################################################################


@_make_tool
def get_dividend_yield_tool(group_name: str, year: int) -> float:
    """Return the dividend yield for the specified group & year (noise tool).

    Args:
        group_name: Canonical investment-group name.
        year: Calendar year.

    Returns:
        float: Dividend yield in percent.
    """

    return get_dividend_yield(group_name, year)


@_make_tool
def list_years_with_data_for_group_tool(group_name: str) -> List[int]:
    """List all calendar years for which *any* metric exists for the group.

    Args:
        group_name: Canonical investment-group name.

    Returns:
        List[int]: Sorted list of calendar years.
    """

    return list_years_with_data_for_group(group_name)


# ---------------------------------------------------------------------------
# Agent construction helper
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a ToolCallingAgent wired to every tool defined above.

    Args:
        model_name: Identifier of the chat-completion model to use.
        api_key: API key for the LLM provider (if required).
        api_base: Alternative API base URL (optional).

    Returns:
        ToolCallingAgent: Ready-to-use agent instance.
    """

    tool_objects = [
        list_all_group_names_tool,
        search_group_by_alias_tool,
        list_metric_names_for_group_year_tool,
        get_metric_value_tool,
        convert_cumulative_index_to_total_return_tool,
        pretty_format_number_tool,
        get_dividend_yield_tool,          # decoy
        list_years_with_data_for_group_tool,  # decoy
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=12,           # generous but finite
        verbosity_level=20,     # ↑ for more debug output
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI wrapper
    """Run the LLM agent on the provided system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent with tool-calling support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model to use")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run the agent --------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist results ---------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": agent_result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
