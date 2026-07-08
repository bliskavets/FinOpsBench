import argparse
import json
from pathlib import Path
from typing import List, Optional, Union

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_categories,
    list_asset_classes_by_category,
    get_asset_amount,
    sum_category_assets,
    calculate_percentage,
    get_asset_category,
    total_assets_under_supervision,
)

###############################################################################
# 1️⃣  OFF-LINE deterministic agent (no external model needed)                #
###############################################################################

def _offline_agent() -> str:
    """Return the correct answer without invoking an LLM.

    For unit-tests / CI we deterministically chain the available helper
    functions to compute the answer to the single hard-coded query that this
    environment is built around.
    """
    numerator = get_asset_amount("Fixed Income", 2016)
    denominator = sum_category_assets("long_term", 2016)
    return calculate_percentage(numerator, denominator)

###############################################################################
# 2️⃣  Optional LLM + *smolagents* tool-calling set-up                         #
###############################################################################

try:
    from smolagents.tools import tool as _smol_tool  # type: ignore
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
except ImportError:  # pragma: no cover – *smolagents* might be absent
    _smol_tool = None  # type: ignore
    ToolCallingAgent = None  # type: ignore
    OpenAIModel = None  # type: ignore


# ---------------------------------------------------------------------------
# Helper: decorate with @tool when *smolagents* is present, else no-op
# ---------------------------------------------------------------------------

def _maybe_tool(fn):
    if _smol_tool is None:
        return fn
    return _smol_tool(fn)


###############################################################################
# 2.a  Thin *wrapper* functions – each exposed as a callable tool             #
###############################################################################

@_maybe_tool
def list_all_categories_tool() -> List[str]:
    """Return all distinct asset categories stored in the database."""
    return list_all_categories()


@_maybe_tool
def list_asset_classes_by_category_tool(category: str) -> List[str]:
    """List every asset class that belongs to *category*.

    Args:
        category: The asset-category label such as ``"long_term"`` or
            ``"liquidity"`` (case-insensitive).
    Returns:
        A list of asset-class names that fall under the specified category.
    """
    return list_asset_classes_by_category(category)


@_maybe_tool
def get_asset_amount_tool(asset_class_name: str, year: int) -> Optional[float]:
    """Fetch AUS (in billions) for a single asset class and year.

    Args:
        asset_class_name: Exact name of the asset class – e.g. ``"Fixed Income"``.
        year: Calendar year (e.g. 2016).
    Returns:
        The AUS amount in billions, or *None* if data is unavailable.
    """
    return get_asset_amount(asset_class_name, year)


@_maybe_tool
def sum_category_assets_tool(category: str, year: int) -> Optional[float]:
    """Aggregate AUS across every asset class in *category* for *year*.

    Args:
        category: Category name (e.g. ``"long_term"``).
        year: Calendar year.
    Returns:
        Sum of AUS (billions) for that category & year, or *None* if absent.
    """
    return sum_category_assets(category, year)


@_maybe_tool
def calculate_percentage_tool(part: float, whole: float, precision: int = 0) -> str:
    """Compute *part / whole* expressed as a percentage string.

    Args:
        part: Numerator value.
        whole: Denominator value – must be non-zero.
        precision: Optional number of decimal places. ``0`` → round to integer.
    Returns:
        Percentage string such as ``"59%"`` or ``"58.8%"``.
    """
    return calculate_percentage(part, whole, precision)


@_maybe_tool
def get_asset_category_tool(asset_class_name: str) -> Optional[str]:
    """Return the category (e.g. ``"long_term"``) for the given asset class.

    Args:
        asset_class_name: Name of the asset class.
    Returns:
        The category label or *None* if the asset class is unknown.
    """
    return get_asset_category(asset_class_name)


@_maybe_tool
def total_assets_under_supervision_tool(year: int) -> Optional[float]:
    """Return the sum of AUS across *all* categories for *year*.

    Args:
        year: Calendar year.
    Returns:
        Total AUS (billions) for the given year, or *None* if no data.
    """
    return total_assets_under_supervision(year)


# ---------------------------------------------------------------------------
# Toolbox exported to the model
# ---------------------------------------------------------------------------
_TOOL_OBJECTS = [
    list_all_categories_tool,
    list_asset_classes_by_category_tool,
    get_asset_amount_tool,
    sum_category_assets_tool,
    calculate_percentage_tool,
    get_asset_category_tool,
    total_assets_under_supervision_tool,
]

###############################################################################
# 2.b  Helper to construct a ToolCallingAgent                                 #
###############################################################################

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    if ToolCallingAgent is None or OpenAIModel is None:
        raise ImportError(
            "smolagents is not installed. Run with --model_name offline_tool_agent "
            "or install smolagents."
        )

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=_TOOL_OBJECTS,
        model=model,
        max_steps=8,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# 3️⃣  CLI entry-point                                                        #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent (offline or LLM-backed) and write outputs to files."""

    parser = argparse.ArgumentParser(description="Synthetic-finance QA agent runner")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  OFF-LINE deterministic execution
    # ---------------------------------------------------------------------
    if args.model_name.strip().lower() == "offline_tool_agent":
        answer = _offline_agent()
        verbose = {
            "mode": "offline",
            "reasoning": "Deterministic tool-chain execution.",
            "answer": answer,
        }
    else:
        # -----------------------------------------------------------------
        # 2️⃣  LLM + smolagents execution
        # -----------------------------------------------------------------
        if ToolCallingAgent is None:
            raise RuntimeError(
                "smolagents is not installed but a model name other than "
                "'offline_tool_agent' was provided."
            )

        system_prompt = Path(args.system_prompt_file).read_text()
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        answer = result.output.strip()

        # Serialise interaction for debugging
        messages_serialised: List[Union[dict, str]] = []
        for m in getattr(result, "messages", []):
            try:
                messages_serialised.append(m.to_dict())  # type: ignore[attr-defined]
            except Exception:
                messages_serialised.append(str(m))

        verbose = {
            "mode": "llm",
            "answer": answer,
            "messages": messages_serialised,
        }

    # ---------------------------------------------------------------------
    # Persist outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose, indent=2))


if __name__ == "__main__":
    main()
