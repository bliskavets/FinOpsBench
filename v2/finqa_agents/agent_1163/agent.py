import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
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
# Domain-specific callables that live in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_segments_by_keyword,
    get_parent_segment,
    list_child_segments,
    get_segment_revenue,
    calculate_percentage_change,
    top_segments_by_revenue,
    list_all_financial_statement_line_items,
)

################################################################################
# 1.  Wrap low-level functions with @tool so that *smolagents* can call them.
################################################################################

@_make_tool
def find_segments_by_keyword_tool(keyword: str) -> List[Tuple[int, str]]:  # noqa: D401,E501
    """Search *segments_catalog* for segment names that contain *keyword*.

    Args:
        keyword: Case-insensitive substring to look for in ``segment_name``.

    Returns:
        A list of ``(segment_id, segment_name)`` tuples sorted alphabetically.
    """
    return find_segments_by_keyword(keyword)


@_make_tool
def get_parent_segment_tool(segment_id: int) -> Optional[Tuple[int, str]]:  # noqa: D401,E501
    """Return the **parent** segment for *segment_id*.

    Args:
        segment_id: Internal identifier of the child segment whose parent
            should be looked up.

    Returns:
        ``(parent_segment_id, parent_segment_name)`` if a parent exists, or
        ``None`` when *segment_id* refers to a top-level segment.
    """
    return get_parent_segment(segment_id)


@_make_tool
def list_child_segments_tool(parent_segment_id: int) -> List[Tuple[int, str]]:  # noqa: D401,E501
    """List **direct children** of a given parent segment.

    Args:
        parent_segment_id: Segment identifier whose immediate children are
            requested.

    Returns:
        A list of ``(segment_id, segment_name)`` tuples for each child segment.
    """
    return list_child_segments(parent_segment_id)


@_make_tool
def get_segment_revenue_tool(segment_id: int, year: int) -> float:  # noqa: D401,E501
    """Fetch revenue for a segment in a given year.

    Args:
        segment_id: Identifier of the segment whose revenue is required.
        year: Fiscal year (e.g., ``2009``).

    Returns:
        Revenue expressed in **millions of USD**.
    """
    return get_segment_revenue(segment_id, year)


@_make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float) -> float:  # noqa: D401,E501
    """Generic percentage-change helper.

    Args:
        new_value: The more recent datapoint.
        old_value: The earlier datapoint (denominator in the calculation).

    Returns:
        Percentage change from *old_value* to *new_value* (positive or
        negative), **not** a fraction.
    """
    return calculate_percentage_change(new_value, old_value)


# ----------------------------  Distractor tools  ----------------------------

@_make_tool
def top_segments_by_revenue_tool(year: int, n: int = 3) -> List[Tuple[str, float]]:  # noqa: D401,E501
    """Return the *n* largest segments by revenue for *year* (decoy).

    Args:
        year: Fiscal year.
        n: Number of top segments to return (default: 3).

    Returns:
        A list of ``(segment_name, revenue_millions)`` tuples sorted by revenue
        in descending order.
    """
    return top_segments_by_revenue(year, n)


@_make_tool
def list_all_financial_statement_line_items_tool(year: int) -> List[Tuple[str, float]]:  # noqa: D401,E501
    """Return decorative income-statement line items for *year* (decoy).

    Args:
        year: Fiscal year whose line items are requested.

    Returns:
        A list of ``(line_item_name, amount)`` tuples.  Not needed for the main
        question; provided only to enlarge the search space.
    """
    return list_all_financial_statement_line_items(year)

################################################################################
# 2.  Agent factory
################################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *ToolCallingAgent* wired to our toolset."""

    tools = [
        find_segments_by_keyword_tool,
        get_parent_segment_tool,
        list_child_segments_tool,
        get_segment_revenue_tool,
        calculate_percentage_change_tool,
        top_segments_by_revenue_tool,
        list_all_financial_statement_line_items_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=llm,
        max_steps=10,
        verbosity_level=2,
        return_full_result=True,
    )

################################################################################
# 3.  CLI entry-point
################################################################################

def main() -> None:  # noqa: D401
    """Run the agent on the supplied system prompt and write outputs to disk."""

    parser = argparse.ArgumentParser(description="Execute the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent’s final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent’s reasoning & tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var OPENAI_API_KEY is honoured)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = str(result.output).strip()

    verbose_payload = {
        "output": final_answer,
        "messages": [m.__dict__ if hasattr(m, "__dict__") else str(m) for m in result.messages],
    }

    # 3️⃣  Persist artefacts
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
