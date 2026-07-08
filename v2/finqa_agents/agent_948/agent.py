import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents -----------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented toolset) ----------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_segments,
    list_revenue_categories,
    list_regions,
    get_net_revenue,
    sum_numbers,
    compute_percentage,
)

# ---------------------------------------------------------------------------
#  Wrap each helper with smolagents @tool decorator.  NOTE: smolagents cannot
#  parse typing.Sequence – we must use concrete builtin containers like List.
# ---------------------------------------------------------------------------


@_make_tool
def list_segments_tool() -> List[str]:
    """Return all business-segment identifiers present in the finance DB."""

    return list_segments()


@_make_tool
def list_revenue_categories_tool(segment: str) -> List[str]:
    """List the canonical revenue categories for a given business segment.

    Args:
        segment: Business-segment identifier (case-insensitive).

    Returns:
        A list with canonical revenue-category names that belong to *segment*.
    """

    return list_revenue_categories(segment)


@_make_tool
def list_regions_tool() -> List[str]:
    """Return the geographical regions used when splitting revenues."""

    return list_regions()


@_make_tool
def get_net_revenue_tool(category: str, year: int, region: str) -> float:
    """Fetch the net-revenue amount for a specific *category*, *year* and *region*.

    Args:
        category: Canonical revenue-category identifier.
        year: Fiscal year (e.g., 2011).
        region: Geographical region identifier (e.g., "Americas").

    Returns:
        Net revenue expressed in millions of USD.  Returns ``0.0`` if the
        combination is missing from the dataset.
    """

    return get_net_revenue(category, year, region)


@_make_tool
def sum_numbers_tool(values: List[float]) -> float:
    """Return the arithmetic sum of *values*.

    Args:
        values: List of numeric values.

    Returns:
        The sum of *values*.
    """

    return sum_numbers(values)


@_make_tool
def compute_percentage_tool(part: float, whole: float) -> str:
    """Express *part* as a percentage of *whole*.

    Args:
        part: Numerator value.
        whole: Denominator value.

    Returns:
        Percentage string rounded to the nearest integer and suffixed with
        "%" (e.g., "52%").  If *whole* is zero, returns the string
        "undefined".
    """

    return compute_percentage(part, whole)


TOOLS: List[Tool] = [
    list_segments_tool,
    list_revenue_categories_tool,
    list_regions_tool,
    get_net_revenue_tool,
    sum_numbers_tool,
    compute_percentage_tool,
]

# ---------------------------------------------------------------------------
# Agent construction helper -------------------------------------------------
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a ToolCallingAgent wired to the finance tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point -----------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the finance Q&A agent")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent & obtain answer
    agent = build_agent(
        model_name=args.model_name, api_key=args.api_key, api_base=args.api_base
    )
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "answer": result.output,
        "messages": [
            m.dict() if hasattr(m, "dict") else str(m)  # type: ignore[attr-defined]
            for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
