import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – expected in eval/runtime env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"  # noqa: E501
        "`pip install smolagents` before executing this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions pulled from our augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402  pylint: disable=wrong-import-position
    list_segments,
    get_segment_id,
    list_financial_metrics_for_segment_year,
    get_financial_value,
    list_customer_groups,
    get_customer_group_id,
    get_customer_sales_percentage,
    get_operating_earnings,       # distraction
    list_metrics_available,       # distraction
)

# ---------------------------------------------------------------------------
# Wrap *each* plain-python helper in a @tool-decorated function with a fully
# specified Google-style docstring so that smolagents can derive the JSON schema
# ---------------------------------------------------------------------------


@_tool
def list_segments_tool() -> List[str]:
    """Return all business-segment names stored in the synthetic database.

    Returns:
        A list of segment names such as ``["Home and Networks Mobility", ...]``.
    """
    return list_segments()


@_tool
def get_segment_id_tool(segment_name: str) -> int:
    """Translate a *segment_name* into the internal numeric segment identifier.

    Args:
        segment_name: The exact segment name obtained from :pyfunc:`list_segments_tool`.

    Returns:
        The integer ``segment_id`` that uniquely identifies the segment inside the DB.
    """
    return get_segment_id(segment_name)


@_tool
def list_financial_metrics_for_segment_year_tool(segment_id: int, year: int) -> List[str]:
    """List all financial metric labels for the given segment and fiscal year.

    Args:
        segment_id: The numeric ID of the segment (see :pyfunc:`get_segment_id_tool`).
        year: Four-digit fiscal year, e.g. ``2008``.

    Returns:
        A list of metric names such as ``["net_sales_million", "operating_earnings_million"]``.
    """
    return list_financial_metrics_for_segment_year(segment_id, year)


@_tool
def get_financial_value_tool(segment_id: int, year: int, metric: str) -> float:
    """Fetch the numeric *value* for a specific financial metric.

    Args:
        segment_id: Numeric identifier of the segment.
        year: Fiscal year.
        metric: Metric label to retrieve (e.g. ``"net_sales_million"``).

    Returns:
        The value for the requested metric expressed in millions of USD.
    """
    return get_financial_value(segment_id, year, metric)


@_tool
def list_customer_groups_tool() -> List[str]:
    """Return the textual descriptions of all predefined customer groups.

    Returns:
        A list such as ``["Top5", "Top10", "InternationalCustomers"]``.
    """
    return list_customer_groups()


@_tool
def get_customer_group_id_tool(group_description: str) -> int:
    """Translate a *group_description* (e.g. ``"Top5"``) to its internal ID.

    Args:
        group_description: Human-readable customer group label.

    Returns:
        Integer ``group_id`` corresponding to the supplied description.
    """
    return get_customer_group_id(group_description)


@_tool
def get_customer_sales_percentage_tool(segment_id: int, year: int, group_description: str) -> float:
    """Return the percentage of sales attributable to a customer group.

    Args:
        segment_id: Numeric identifier of the segment of interest.
        year: Fiscal year.
        group_description: Customer group label, e.g. ``"Top5"``.

    Returns:
        Percentage value such as ``41.0`` meaning 41 %.
    """
    return get_customer_sales_percentage(segment_id, year, group_description)


# ---------------------------------------------------------------------------
# Distractor / supplementary tools – **not necessary** for the optimal plan
# ---------------------------------------------------------------------------


@_tool
def get_operating_earnings_tool(segment_name: str, year: int) -> float:
    """Fetch operating earnings (a red-herring tool).

    Args:
        segment_name: Business segment name.
        year: Fiscal year.

    Returns:
        Operating earnings in millions of USD.
    """
    return get_operating_earnings(segment_name, year)


@_tool
def list_metrics_available_tool() -> Dict[str, List[int]]:
    """List every metric tracked in the DB together with the years available.

    Returns:
        Mapping from metric name to a list of years.
    """
    return list_metrics_available()


# ---------------------------------------------------------------------------
# Build a fully configured ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a :class:`smolagents.ToolCallingAgent` wired to our tools.

    Args:
        model_name: OpenAI chat-model name, e.g. ``"gpt-3.5-turbo-0613"``.
        api_key:  OpenAI API key (if ``None`` the library will fall back to the ``OPENAI_API_KEY`` env-var).
        api_base: Optional custom API base URL.

    Returns:
        A configured ``ToolCallingAgent`` instance ready to run.
    """

    tools = [
        list_segments_tool,
        get_segment_id_tool,
        list_financial_metrics_for_segment_year_tool,
        get_financial_value_tool,
        list_customer_groups_tool,
        get_customer_group_id_tool,
        get_customer_sales_percentage_tool,
        # Distraction tools
        get_operating_earnings_tool,
        list_metrics_available_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=llm,
        max_steps=12,      # generous allowance for multi-hop reasoning
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Execute the LLM-powered agent and persist its answer & reasoning trace."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for verbose reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt text
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(
        json.dumps({"answer": final_answer, "messages": result.messages}, default=str, indent=2)
    )


if __name__ == "__main__":
    main()
