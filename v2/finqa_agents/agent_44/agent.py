import argparse
import json
import os
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation runtime provides this
    raise ImportError(
        "The 'smolagents' package is required for agent.py to run. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific primitive functions (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    get_asset_classes_by_top_category,
    get_average_aus,
    get_total_long_term_aus,
    compute_percentage,
    # ––– distraction helpers –––
    list_regions,
    get_regional_aus,
    get_top_category_for_asset,
)

###############################################################################
# Wrap primitives with `@tool` so the LLM can discover & invoke them.
# Each wrapper keeps a full Google-style docstring – the smolagents schema
# generator requires every argument to be documented.
###############################################################################

@_make_tool
def list_available_years_tool() -> List[int]:
    """Return all calendar years for which AUS data exist in the database."""
    return list_available_years()


@_make_tool
def get_asset_classes_by_top_category_tool(top_category: str) -> List[str]:
    """Return asset-class names tagged with a given *top_category*.

    Args:
        top_category: Broad category name such as "long-term" or "liquidity".
    Returns:
        A list of asset-class names that belong to *top_category*.
    """
    return get_asset_classes_by_top_category(top_category)


@_make_tool
def get_average_aus_tool(year: int, asset_class: str) -> float:
    """Fetch the average Assets-Under-Supervision (AUS) figure.

    Args:
        year: Calendar year (e.g., 2015).
        asset_class: Asset-class name (e.g., "fixed income").
    Returns:
        Average AUS in **billions** of U.S. dollars for the specified inputs.
    """
    return get_average_aus(year, asset_class)


@_make_tool
def get_total_long_term_aus_tool(year: int) -> float:
    """Return the *total long-term* AUS for a given year.

    Args:
        year: Calendar year whose long-term AUS aggregation is requested.
    Returns:
        Total long-term AUS (billions of USD).
    """
    return get_total_long_term_aus(year)


@_make_tool
def compute_percentage_tool(numerator: float, denominator: float, round_to: int = 0) -> str:
    """Compute *numerator / denominator* as a percentage string.

    Args:
        numerator: Value that forms the top of the fraction.
        denominator: Value that forms the bottom of the fraction.
        round_to: Number of decimal places to round to (default: 0).
    Returns:
        Percentage string formatted with a trailing "%" sign (e.g., "57% ").
    """
    return compute_percentage(numerator, denominator, round_to)

###############################################################################
# Distraction / noise wrappers – exposed to replicate real-world clutter.
###############################################################################

@_make_tool
def list_regions_tool() -> List[str]:
    """Return the geographic regions stored in the database (irrelevant)."""
    return list_regions()


@_make_tool
def get_regional_aus_tool(year: int, region: str, asset_class: str) -> float:
    """Return fabricated regional AUS data – **decoy**.

    Args:
        year: Calendar year.
        region: Region name (e.g., "EMEA").
        asset_class: Asset-class name.
    Returns:
        Fabricated AUS figure (billions of USD) for the provided inputs.
    """
    return get_regional_aus(year, region, asset_class)


@_make_tool
def get_top_category_for_asset_tool(asset_class: str) -> str:
    """Return the *top_category* for an asset class (auxiliary info).

    Args:
        asset_class: Asset-class name whose category is requested.
    Returns:
        The top-level category label assigned to that asset class.
    """
    return get_top_category_for_asset(asset_class)

# ---------------------------------------------------------------------------
# Build the ToolCallingAgent wired to our wrappers
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a smolagents.ToolCallingAgent pre-loaded with all wrappers."""

    tool_objects: List[Tool] = [
        list_available_years_tool,
        get_asset_classes_by_top_category_tool,
        get_average_aus_tool,
        get_total_long_term_aus_tool,
        compute_percentage_tool,
        # distractions
        list_regions_tool,
        get_regional_aus_tool,
        get_top_category_for_asset_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=12,
        verbosity_level=20,  # include detailed reasoning trace
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Execute one agent run and persist both the answer and verbose trace."""

    parser = argparse.ArgumentParser(description="Run the AUS reasoning agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="File to store the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model ID for OpenAI-compatible API")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"), help="API key for the chat model")
    parser.add_argument("--api_base", default=None, help="Alternate base URL for OpenAI-compatible endpoints")
    args = parser.parse_args()

    # 1️⃣  Load system prompt text
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build agent and run it
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    agent_response = agent.run(system_prompt)
    final_answer: str = agent_response.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_response.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()