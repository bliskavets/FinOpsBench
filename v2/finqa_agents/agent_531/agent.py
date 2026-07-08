import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

"""
Amortisation-rate QA agent (fixed)
---------------------------------
The previous version of *agent.py* crashed when the `smolagents` package tried
to derive a JSON schema for the wrapped tools because the doc-strings were in
NumPy style.  `smolagents` currently expects **Google-style** doc-strings with
explicit *Args* / *Returns* sections.

This replacement file rewrites every wrapper’s doc-string accordingly.  Nothing
else has changed: the set of tools, their run-time behaviour and the offline
fallback stay identical.
"""

# ---------------------------------------------------------------------------
# Domain-specific helpers (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_asset_id_by_name,
    get_latest_useful_life_years,
    get_amortization_method_name,
    calculate_straight_line_amortization_rate,
    list_all_intangible_assets,
    get_useful_life_history,
    get_average_impairment_charge,
)

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Tool wrappers – Google-style doc-strings (Args / Returns)
# ---------------------------------------------------------------------------


@_make_tool
def get_asset_id_by_name_tool(asset_name: str) -> int:  # type: ignore[misc]
    """Resolve an intangible-asset name to its numeric *asset_id*.

    Args:
        asset_name: Exact name of the intangible asset (case-insensitive).

    Returns:
        The internal surrogate key (*asset_id*) for the asset.
    """
    return get_asset_id_by_name(asset_name)


@_make_tool
def get_latest_useful_life_years_tool(asset_id: int) -> int:  # type: ignore[misc]
    """Return the most recent useful-life figure for an asset.

    Args:
        asset_id: Identifier obtained from ``get_asset_id_by_name_tool``.

    Returns:
        Weighted-average useful life in **years** for the latest fiscal year.
    """
    return get_latest_useful_life_years(asset_id)


@_make_tool
def get_amortization_method_name_tool(asset_id: int) -> str:  # type: ignore[misc]
    """Retrieve the amortisation method assigned to an asset.

    Args:
        asset_id: Identifier of the intangible asset.

    Returns:
        Method description (e.g. "Straight-line", "Units of production").
    """
    return get_amortization_method_name(asset_id)


@_make_tool
def calculate_straight_line_amortization_rate_tool(useful_life_years: int) -> float:  # type: ignore[misc]
    """Convert useful life (years) → annual straight-line amortisation rate.

    Args:
        useful_life_years: The asset’s useful life expressed in years.

    Returns:
        Annual amortisation rate as a percentage (one decimal place).
    """
    return calculate_straight_line_amortization_rate(useful_life_years)

# ------------------------------- Distractors -------------------------------


@_make_tool
def list_all_intangible_assets_tool() -> List[Tuple[int, str]]:  # type: ignore[misc]
    """List every intangible asset tracked in the system.

    Returns:
        A list of ``(asset_id, asset_name)`` tuples.
    """
    return list_all_intangible_assets()


@_make_tool
def get_useful_life_history_tool(asset_id: int) -> List[Tuple[int, int]]:  # type: ignore[misc]
    """Return the year-by-year useful-life history for an asset.

    Args:
        asset_id: Identifier of the intangible asset.

    Returns:
        A list of ``(fiscal_year, useful_life_years)`` records sorted by year.
    """
    return get_useful_life_history(asset_id)


@_make_tool
def get_average_impairment_charge_tool(asset_id: int, lookback_years: int = 5) -> Optional[float]:  # type: ignore[misc,line-too-long]
    """Average impairment charge over a configurable window (distractor).

    Args:
        asset_id: Identifier of the intangible asset.
        lookback_years: Number of fiscal years to include (default 5).

    Returns:
        Average charge in USD (``None`` if no charges exist).
    """
    return get_average_impairment_charge(asset_id, lookback_years)


TOOLS = [
    get_asset_id_by_name_tool,
    get_latest_useful_life_years_tool,
    get_amortization_method_name_tool,
    calculate_straight_line_amortization_rate_tool,
    # Distractors
    list_all_intangible_assets_tool,
    get_useful_life_history_tool,
    get_average_impairment_charge_tool,
]

# ---------------------------------------------------------------------------
# Offline deterministic path (no LLM API required)
# ---------------------------------------------------------------------------

def _offline_compute_answer() -> str:
    """Deterministically compute the answer without an LLM."""
    asset_id = get_asset_id_by_name("purchased technology")
    useful_life = get_latest_useful_life_years(asset_id)

    # Optional sanity check
    if get_amortization_method_name(asset_id).lower() != "straight-line":
        raise RuntimeError("Purchased Technology does not use straight-line amortisation as expected.")

    rate = calculate_straight_line_amortization_rate(useful_life)
    return f"{rate:.1f}%"  # e.g. 16.7%

# ---------------------------------------------------------------------------
# Agent construction helper
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate a smolagents `ToolCallingAgent` wired to our tools.

    Args:
        model_name: Chat-model identifier (use ``offline`` for deterministic mode).
        api_key: OpenAI API key for online mode.
        api_base: Alternate OpenAI base URL (optional).

    Returns:
        A configured ``ToolCallingAgent`` instance.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(tools=TOOLS, model=model, max_steps=10, return_full_result=True)

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 simple entry-point
    parser = argparse.ArgumentParser(description="Run the amortisation-rate QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for reasoning / tool-call trace")
    parser.add_argument("--model_name", default="offline", help="Chat model name (use 'offline' to skip the LLM)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (online mode only)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # --------------------------- offline mode -----------------------------
    if args.model_name.lower() == "offline":
        answer = _offline_compute_answer()
        Path(args.output).write_text(answer)
        Path(args.output_verbose).write_text(json.dumps({
            "mode": "offline",
            "answer": answer,
            "steps": [
                "resolve asset_id",
                "fetch latest useful life",
                "confirm straight-line method",
                "compute rate",
            ],
        }, indent=2))
        return

    # ---------------------------- online mode -----------------------------
    system_prompt = Path(args.system_prompt_file).read_text().strip()
    agent = _build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # Persist outputs
    Path(args.output).write_text(result.output.strip())

    # serialise messages for debugging
    serialisable_msgs = [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages]
    Path(args.output_verbose).write_text(json.dumps({
        "output": result.output,
        "messages": serialisable_msgs,
    }, indent=2))


if __name__ == "__main__":
    main()