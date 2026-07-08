import argparse
import json
import os
import sys
from pathlib import Path
from typing import List, Optional

"""
Corrected agent.py
===================
This file replaces the accidentally-merged/duplicated version that imported
non-existent helper functions (e.g. *get_standard_sensitivity_libor_shift*).
Only the tools that are **really available** inside *tools_augmented.py* are
wrapped and exposed to the language-model agent.

The overall control-flow, CLI flags and smolagents usage remain identical to
the originally intended design – we simply cleaned up the import section and
removed all stray / irrelevant utilities so that the script runs without
ImportErrors.
"""

# ---------------------------------------------------------------------------
# External dependencies – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – runtime provides this pkg
    raise ImportError(
        "The 'smolagents' package is required for agent.py to run. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific primitives (ALL **exist** in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    # core – needed for the correct multi-hop plan
    list_available_years,
    get_asset_classes_by_top_category,
    get_average_aus,
    get_total_long_term_aus,
    compute_percentage,
    # distraction helpers – present in the module but not required
    list_regions,
    get_regional_aus,
    get_top_category_for_asset,
)

###############################################################################
# 1.  Wrap primitives with @tool so the LLM can discover & call them
###############################################################################

@_make_tool
def list_available_years_tool() -> List[int]:
    """Return all calendar years for which AUS data exist in the DB."""
    return list_available_years()


@_make_tool
def get_asset_classes_by_top_category_tool(top_category: str) -> List[str]:
    """List asset-class names tagged with *top_category* (e.g. "long-term")."""
    return get_asset_classes_by_top_category(top_category)


@_make_tool
def get_average_aus_tool(year: int, asset_class: str) -> float:
    """Fetch the average AUS (in billions USD) for *asset_class* in *year*."""
    return get_average_aus(year, asset_class)


@_make_tool
def get_total_long_term_aus_tool(year: int) -> float:
    """Return the pre-calculated "total long-term" AUS figure for *year*."""
    return get_total_long_term_aus(year)


@_make_tool
def compute_percentage_tool(numerator: float, denominator: float, round_to: int = 0) -> str:
    """Utility to turn a ratio into a percentage string (e.g. "57%")."""
    return compute_percentage(numerator, denominator, round_to)

# ---------------------------------------------------------------------------
# Distraction / noise wrappers – keep them exposed to mimic real clutter
# ---------------------------------------------------------------------------

@_make_tool
def list_regions_tool() -> List[str]:
    """List geographic regions stored in the DB (irrelevant to the task)."""
    return list_regions()


@_make_tool
def get_regional_aus_tool(year: int, region: str, asset_class: str) -> float:
    """Return fabricated, **irrelevant** regional AUS numbers (decoy)."""
    return get_regional_aus(year, region, asset_class)


@_make_tool
def get_top_category_for_asset_tool(asset_class: str) -> str:
    """Return the *top_category* label for a given asset class name."""
    return get_top_category_for_asset(asset_class)

###############################################################################
# 2.  Helper to build the ToolCallingAgent
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a smolagents.ToolCallingAgent wired with our tool wrappers."""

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
        verbosity_level=20,  # include reasoning trace
        return_full_result=True,
    )

###############################################################################
# 3.  CLI – mirrors the interface expected by test_agent.py
###############################################################################

def main() -> None:  # noqa: D401
    """Launch the LLM agent, save the answer and a verbose trace."""

    parser = argparse.ArgumentParser(description="Run the AUS reasoning agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="File to store the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"), help="API key for the chat model")
    parser.add_argument("--api_base", default=None, help="Alternate base URL for OpenAI-compatible endpoints")
    args = parser.parse_args()

    # 1️⃣  Read system prompt text
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build agent and run it
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
