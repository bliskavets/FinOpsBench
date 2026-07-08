import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# Third-party dependency -----------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation environment must provide it
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic   ----------------------------------------------------
# ---------------------------------------------------------------------------
# We import the *implementation* helpers from tools_augmented.py and then wrap
# them individually with fresh docstrings that satisfy smol-agents' JSON-schema
# extractor (every argument must be documented).

import tools_augmented as _impl  # noqa: E402  (local import after sys-path ok)

###############################################################################
# Wrapper helpers compatible with smol-agents                                 #
###############################################################################

@_make_tool
def list_all_asset_categories() -> List[str]:
    """Return a list containing *all* asset categories.

    Returns:
        A list with the canonical names of every asset category stored in the
        synthetic finance database (tangible and intangible).
    """
    return _impl.list_all_asset_categories()


@_make_tool
def list_intangible_asset_categories() -> List[str]:
    """Return names of *intangible* asset categories only.

    Returns:
        A list with the canonical names of each *intangible* asset category.
    """
    return _impl.list_intangible_asset_categories()


@_make_tool
def list_aliases_for_category(category_name: str) -> List[str]:
    """List the registered *aliases* for a given asset category.

    Args:
        category_name: Canonical name of the asset category whose aliases you
            want to retrieve.

    Returns:
        A list of alternative labels (aliases) that map to the supplied
        ``category_name``.
    """
    return _impl.list_aliases_for_category(category_name)


@_make_tool
def resolve_alias_to_category(alias_name: str) -> str:
    """Resolve an alias to its canonical asset-category name.

    Args:
        alias_name: The alias label to resolve (case-insensitive).

    Returns:
        The canonical asset-category name that the alias maps to.
    """
    return _impl.resolve_alias_to_category(alias_name)


@_make_tool
def list_available_metrics(category_name: str) -> List[str]:
    """Return metric names stored for the supplied category.

    Args:
        category_name: Canonical name of the asset category whose metrics you
            want to inspect.

    Returns:
        A list of metric names (e.g., ``weighted_average_useful_life``).
    """
    return _impl.list_available_metrics(category_name)


@_make_tool
def get_category_metric(category_name: str, metric_name: str) -> List[Any]:
    """Fetch the numeric value and unit for a *metric* of a category.

    Args:
        category_name: Canonical name of the asset category (e.g., "trademarks").
        metric_name:   Name of the metric to fetch (e.g.,
            "weighted_average_useful_life").

    Returns:
        A two-element list ``[value, unit]`` where ``value`` is a ``float`` and
        ``unit`` is a ``str`` (e.g., ``[7.0, 'years']``).
    """
    value, unit = _impl.get_category_metric(category_name, metric_name)
    return [value, unit]


@_make_tool
def inverse_as_percentage(value: float, decimals: int = 1) -> str:
    """Compute ``1 / value`` as a percentage string.

    Args:
        value:     Denominator used for inversion. Must be non-zero.
        decimals:  Number of decimal places to round the percentage to. Defaults
            to **1**.

    Returns:
        Percentage string, e.g. ``"14.3%"``.
    """
    return _impl.inverse_as_percentage(value, decimals=decimals)


@_make_tool
def get_quarterly_financials(line_item: str, start_date: str, end_date: str) -> List[Dict[str, Any]]:
    """Retrieve quarterly amounts for a line item (distractor tool).

    Args:
        line_item:  Name of the statement line item (e.g., ``"revenue"``).
        start_date: Inclusive start date in ISO format (``YYYY-MM-DD``).
        end_date:   Inclusive end date in ISO format (``YYYY-MM-DD``).

    Returns:
        A list of dictionaries with keys ``period_end`` and ``amount_usd``.
    """
    from datetime import date
    sd = date.fromisoformat(start_date)
    ed = date.fromisoformat(end_date)
    return _impl.get_quarterly_financials(line_item, sd, ed)

###############################################################################
# OFF-LINE deterministic path (no API / network required)                     #
###############################################################################

def _compute_answer_offline() -> str:
    """Deterministic computation of the correct answer (14.3%)."""
    # 1️⃣ find the "trademarks" category among intangibles
    for cat in _impl.list_intangible_asset_categories():
        if cat.lower() == "trademarks":
            trademark_cat = cat
            break
    else:
        raise RuntimeError("'trademarks' category missing in DB")

    # 2️⃣ grab the weighted-average useful life metric
    metric = next(
        m for m in _impl.list_available_metrics(trademark_cat)
        if m.lower() == "weighted_average_useful_life"
    )
    value, unit = _impl.get_category_metric(trademark_cat, metric)
    assert unit.lower() == "years"

    # 3️⃣ convert to annual amortisation rate
    return _impl.inverse_as_percentage(value, decimals=1)  # → '14.3%'

###############################################################################
# Build LLM-powered agent                                                     #
###############################################################################

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=[
            list_all_asset_categories,
            list_intangible_asset_categories,
            list_aliases_for_category,
            resolve_alias_to_category,
            list_available_metrics,
            get_category_metric,
            inverse_as_percentage,
            get_quarterly_financials,  # red-herring tool
        ],
        model=model,
        max_steps=12,
        verbosity_level=0,
        return_full_result=True,
    )
    return agent

###############################################################################
# Main CLI -------------------------------------------------------------------
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent (trademark amortisation rate).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's *final* answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning / tool call history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model ID (use 'offline' for no LLM)")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider, if needed")
    parser.add_argument("--api_base", default=None, help="Base URL for the LLM provider, if non-standard")
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # Decide execution path --------------------------------------------------
    if args.model_name.lower() in {"offline", "dummy", "none"}:
        final_answer = _compute_answer_offline()
        verbose = {
            "mode": "offline",
            "output": final_answer,
            "messages": [
                {"role": "system", "content": system_prompt[:200] + "... (truncated)"},
                {"role": "assistant", "content": final_answer},
            ],
        }
    else:
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        final_answer = str(result.output).strip()
        verbose = {
            "mode": "llm",
            "output": final_answer,
            "messages": [str(m) for m in getattr(result, "messages", [])],
        }

    # Persist outputs --------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
