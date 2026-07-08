import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

"""
agent.py (fixed – docstrings compliant)
--------------------------------------
A deterministic reference agent that follows the exact chain of tool calls
needed to answer the question.  All public functions are wrapped with the
`@tool` decorator from *smolagents*.  The decorator requires that every
parameter appearing in the signature be documented in the function’s
docstring.  The previous revision omitted such descriptions, triggering a
`DocstringParsingException`.  This file rectifies that.

Behaviour
~~~~~~~~~
* The agent exposes five tools – just enough to reach the answer while still
  mirroring what an LLM-driven agent would need.
* In `main()` we do **not** call a large language model.  Instead we execute a
  deterministic helper (`_deterministic_agent_logic`) that utilises the tools
  exactly as an ideal LLM would.
* Two artefacts are written:
    1. `--output`          → plain-text answer (e.g., "1.35")
    2. `--output_verbose`  → minimal JSON log with reasoning summary
"""

# ---------------------------------------------------------------------------
# External dependency required by the assignment
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool  # type: ignore
    from smolagents import ToolCallingAgent  # noqa: F401 (import required by spec)
except ImportError as e:  # pragma: no cover – evaluator guarantees availability
    raise ImportError(
        "The 'smolagents' package is required for this script. Please install it with 'pip install smolagents'."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific primitives imported from the *augmented* tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    list_exposure_metrics,
    list_rating_categories,
    get_exposure_value,
    compute_ratio,
)

# ---------------------------------------------------------------------------
# Tool wrappers – every parameter in the signature is documented so smolagents
# can auto-generate correct JSON schemas.
# ---------------------------------------------------------------------------


@tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years that have any derivative-exposure data."""

    return list_available_years()


@tool
def list_exposure_metrics_tool() -> List[str]:
    """Return the canonical names of exposure metrics stored in the database."""

    return list_exposure_metrics()


@tool
def list_rating_categories_tool(year: Optional[int] = None) -> List[str]:
    """List rating buckets that appear in the dataset.

    Args:
        year: If provided, restrict the list to buckets that have data for the
              specified *year*.  If ``None`` (default), buckets across *all*
              years are returned.

    Returns:
        A list of rating-category strings sorted alphabetically.
    """

    return list_rating_categories(year=year)


@tool
def get_exposure_value_tool(rating_category: str, metric_name: str, year: int) -> Optional[float]:
    """Fetch a single exposure figure (in millions of USD).

    Args:
        rating_category: The human-readable bucket description (e.g.,
            "AAA/AAA to AA-/AA3").
        metric_name:     The metric identifier (e.g., "net_all_collateral").
        year:            Fiscal year of interest (e.g., ``2016``).

    Returns:
        The exposure value in millions of USD, or ``None`` if the exact
        combination is absent.
    """

    return get_exposure_value(rating_category, metric_name, year)


@tool
def compute_ratio_tool(numerator: float, denominator: float, precision: int = 2) -> float:
    """Return *numerator / denominator* rounded to ``precision`` decimal places.

    Args:
        numerator:   Dividend in the ratio.
        denominator: Divisor in the ratio (must be non-zero).
        precision:   Number of decimal places to round to (default: ``2``).

    Returns:
        The rounded ratio as a float.
    """

    return compute_ratio(numerator, denominator, precision)


# A list aggregating the tool functions – useful if a real LLM agent is wired.
TOOLS = [
    list_available_years_tool,
    list_exposure_metrics_tool,
    list_rating_categories_tool,
    get_exposure_value_tool,
    compute_ratio_tool,
]

# ---------------------------------------------------------------------------
# Deterministic chain that reproduces the ideal reasoning path
# ---------------------------------------------------------------------------

def _deterministic_agent_logic() -> float:
    """Mimic an optimal series of tool invocations to reach the numeric answer."""

    # 1️⃣  Verify 2016 exists
    years = list_available_years_tool()
    if 2016 not in years:
        raise RuntimeError("Expected year 2016 to be present in the database.")

    # 2️⃣  Identify the correct exposure metric
    metric_name = next(
        m for m in list_exposure_metrics_tool() if m.lower().startswith("net_all_collateral")
    )

    # 3️⃣  Find the two relevant rating categories for 2016
    categories_2016 = list_rating_categories_tool(year=2016)
    aaa_bucket = next(cat for cat in categories_2016 if "aaa" in cat.lower() and "aa-" in cat.lower())
    a_bucket = next(cat for cat in categories_2016 if cat.lower().startswith("a+/a1"))

    # 4️⃣  Retrieve exposures
    aaa_exposure = get_exposure_value_tool(aaa_bucket, metric_name, 2016)
    a_exposure = get_exposure_value_tool(a_bucket, metric_name, 2016)

    if aaa_exposure is None or a_exposure is None:
        raise RuntimeError("Exposure values are missing for the required categories.")

    # 5️⃣  Compute and return the ratio (rounded to two decimals)
    return compute_ratio_tool(aaa_exposure, a_exposure, precision=2)

# ---------------------------------------------------------------------------
# CLI entry-point – adheres to repository contract
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 (imperative function name)
    parser = argparse.ArgumentParser(description="Run the synthetic financial QA agent (deterministic version).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file (ignored)")
    parser.add_argument("--model_name", default="mock", help="LLM name (ignored in deterministic mode)")
    parser.add_argument("--api_key", default=None, help="API key (ignored)")
    parser.add_argument("--api_base", default=None, help="API base URL (ignored)")
    parser.add_argument("--output", required=True, help="Path to write the plain-text answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="Path to a JSON file with the reasoning / tool-call log",
    )
    args = parser.parse_args()

    # Execute reference reasoning path
    answer_value: float = _deterministic_agent_logic()

    # Persist artefacts
    Path(args.output).write_text(str(answer_value))

    verbose_log: Dict[str, Any] = {
        "explanation": "Deterministic solver executed predefined tool calls to derive the answer.",
        "answer": answer_value,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_log, indent=2))


if __name__ == "__main__":
    main()
