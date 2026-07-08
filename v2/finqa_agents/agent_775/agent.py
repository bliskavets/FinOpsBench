import argparse
import json
from pathlib import Path
from typing import Any, List, Optional, Tuple

from smolagents.models import OpenAIModel  # type: ignore
from smolagents import Tool, ToolCallingAgent  # type: ignore
from smolagents.tools import tool as _wrap_tool  # type: ignore

# ---------------------------------------------------------------------------
# Domain-specific primitive functions implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_segments,
    get_categories_for_segment_year,
    get_annual_revenue,
    get_annual_total_revenue,
    get_quarterly_revenue,             # noise – not required by optimal path
    get_top_segments_by_total_revenue, # noise – not required by optimal path
)

# ---------------------------------------------------------------------------
# 1️⃣  Wrap low-level functions as *smolagents* tools
# ---------------------------------------------------------------------------

@_wrap_tool
def list_available_segments_tool() -> List[str]:
    """Return all business segments available in the structured dataset.

    Returns:
        List[str]: A list such as ``["Investing & Lending", "Institutional Client Services", …]``.
    """
    return list_available_segments()


@_wrap_tool
def get_categories_for_segment_year_tool(segment_name: str, year: int) -> List[str]:
    """Return revenue categories reported for *segment_name* in *year*.

    Args:
        segment_name: Exact segment name stored in the DB (case-sensitive).
        year: Four-digit fiscal year (e.g. ``2013``).

    Returns:
        List[str]: Category names, e.g. ``["equity securities", "other"]``.
    """
    return get_categories_for_segment_year(segment_name, year)


@_wrap_tool
def get_annual_revenue_tool(segment_name: str, year: int, category_name: str) -> Optional[float]:
    """Return annual revenue (USD millions) for a specific category.

    Args:
        segment_name: Business segment (e.g. ``"Investing & Lending"``).
        year: Fiscal year (e.g. ``2013``).
        category_name: Revenue category.

    Returns:
        Optional[float]: Revenue in millions, or ``None`` if missing.
    """
    return get_annual_revenue(segment_name, year, category_name)


@_wrap_tool
def get_annual_total_revenue_tool(segment_name: str, year: int) -> Optional[float]:
    """Return total net revenues (USD millions) for a segment/year.

    Args:
        segment_name: Business segment.
        year: Fiscal year.

    Returns:
        Optional[float]: Total revenue in millions, or ``None`` if absent.
    """
    return get_annual_total_revenue(segment_name, year)

# ----------------------------- Noise tools ----------------------------------

@_wrap_tool
def get_quarterly_revenue_tool(segment_name: str, year: int, quarter: str, category_name: str) -> Optional[float]:
    """Return quarterly revenue (USD millions). Mostly a distractor.

    Args:
        segment_name: Business segment name.
        year: Fiscal year (e.g. ``2013``).
        quarter: One of ``"Q1"`` … ``"Q4"``.
        category_name: Revenue category.

    Returns:
        Optional[float]: Quarterly revenue or ``None`` if not available.
    """
    return get_quarterly_revenue(segment_name, year, quarter, category_name)


@_wrap_tool
def get_top_segments_by_total_revenue_tool(year: int, limit: int = 3) -> List[Tuple[str, float]]:
    """Return the *limit* segments with the highest total revenue in *year*.

    Args:
        year: Fiscal year.
        limit: Number of segments to return (default 3).

    Returns:
        List[Tuple[str, float]]: ``(segment_name, total_revenue_millions)`` tuples.
    """
    return get_top_segments_by_total_revenue(year, limit)


# List of tools exposed to the LLM
TOOLS: List[Tool] = [
    list_available_segments_tool,
    get_categories_for_segment_year_tool,
    get_annual_revenue_tool,
    get_annual_total_revenue_tool,
    get_quarterly_revenue_tool,            # noise
    get_top_segments_by_total_revenue_tool # noise
]

# ---------------------------------------------------------------------------
# 2️⃣  Helper to build a ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a *ToolCallingAgent* configured with our tools."""
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# 3️⃣  CLI entry-point
# ---------------------------------------------------------------------------

def _serialise_for_json(obj: Any) -> Any:
    """Best-effort conversion of arbitrary objects so that ``json.dumps`` works."""
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    if isinstance(obj, list):
        return [_serialise_for_json(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _serialise_for_json(v) for k, v in obj.items()}
    # Fallback – use ``str`` representation
    return str(obj)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Investing & Lending QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool-call history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI / compatible API key")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL, if any")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist the *plain* answer
    Path(args.output).write_text(final_answer)

    # 4️⃣  Persist a JSON-serialisable verbose object for debugging
    verbose_payload = {
        "output": final_answer,
        # Convert messages / tool calls etc. into strings so they serialise cleanly
        "messages": [str(m) for m in getattr(result, "messages", [])],
        "tool_calls": _serialise_for_json(getattr(result, "tool_calls", [])),
    }

    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
