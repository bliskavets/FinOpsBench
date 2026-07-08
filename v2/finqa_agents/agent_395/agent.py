import argparse
import json
from pathlib import Path
from typing import Optional, List

from smolagents.models import OpenAIModel

try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent.\n"
        "Install it via  pip install smolagents  before execution."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-level helper functions implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_year_to_id,
    list_available_years,
    list_revenue_types,
    fetch_revenue_amount,
    calculate_percentage,
    fetch_segment_revenue,  # deliberately superfluous – may distract LLM
)

###############################################################################
# Wrap every domain function in a *smolagents* Tool so the LLM can invoke it.
###############################################################################

@_make_tool
def resolve_year_to_id_tool(year: int) -> int:  # noqa: D401
    """Return the internal database identifier for *year*.

    Args:
        year: Fiscal year expressed as a four-digit integer (e.g. ``2014``).

    Returns:
        Surrogate key (primary-key ID) used inside the database for that year.
    """
    return resolve_year_to_id(year)


@_make_tool
def list_available_years_tool() -> List[int]:  # noqa: D401
    """List every fiscal year stored in the database.

    Returns:
        A list of years sorted in ascending order (e.g. ``[2012, 2013, 2014]``).
    """
    return list_available_years()


@_make_tool
def list_revenue_types_tool() -> List[str]:  # noqa: D401
    """Return all revenue category names present in the dataset.

    Returns:
        A list of strings such as ``["total_sales", "intersegment_sales", ...]``.
    """
    return list_revenue_types()


@_make_tool
def fetch_revenue_amount_tool(year_id: int, revenue_type_name: str) -> float:  # noqa: D401
    """Fetch the numeric *amount* recorded for a revenue type in a given year.

    Args:
        year_id: The internal row ID retrieved via ``resolve_year_to_id``.
        revenue_type_name: Exact revenue type name (e.g. ``"total_sales"``).

    Returns:
        The revenue figure as a floating-point number.
    """
    return fetch_revenue_amount(year_id, revenue_type_name)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float, decimals: int = 2) -> str:  # noqa: D401
    """Convert *numerator / denominator* into a percentage string.

    Args:
        numerator: The value that represents the part.
        denominator: The value that represents the whole.
        decimals: Number of decimal places to include in the string (default 2).

    Returns:
        Percentage formatted as a string, e.g. ``"12.34%"``.
    """
    return calculate_percentage(numerator, denominator, decimals)


@_make_tool
def fetch_segment_revenue_tool(segment_name: str, year: int) -> float:  # noqa: D401
    """Retrieve revenue for a given *segment* in a specific *year*.

    Args:
        segment_name: Name of the operating segment (e.g. ``"Energy"``).
        year: Fiscal year (e.g. ``2014``).

    Returns:
        Segment revenue as a float.  (This tool is a purposeful distraction.)
    """
    return fetch_segment_revenue(segment_name, year)


###############################################################################
# Helper to build the ToolCallingAgent instance
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a *ToolCallingAgent* wired to the declared tools.

    Args:
        model_name: Identifier of the chat model (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key: API key for the backend (OpenAI or compatible).
        api_base: Optional override for the HTTP endpoint.

    Returns:
        A configured ``ToolCallingAgent`` ready to run.
    """

    tool_objects = [
        resolve_year_to_id_tool,
        list_available_years_tool,
        list_revenue_types_tool,
        fetch_revenue_amount_tool,
        calculate_percentage_tool,
        fetch_segment_revenue_tool,  # included though not required
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point – mirrors the interface required by the evaluation harness.
###############################################################################

def main() -> None:  # noqa: D401
    """Launch the agent with the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Path to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for verbose reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key or compatible")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and execute agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    verbose_payload = {
        "output": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
