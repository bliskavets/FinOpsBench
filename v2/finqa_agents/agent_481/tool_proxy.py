from __future__ import annotations

"""tool_proxy.py –  bridges `tools_augmented.py` with *smolagents*

The `agent_runner.py` script imports the list ``TOOLS`` from this file and
hands it to a `ToolCallingAgent`.  Every public helper from
`tools_augmented.py` is therefore wrapped with the ``@tool`` decorator that
ships with *smolagents* **and** is documented with Google-style docstrings so
that *smolagents* can auto-generate a JSON schema for each tool.
"""

from pathlib import Path
from typing import Any, List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# 1️⃣  Ensure the SQLite DB required by tools_augmented.py exists
# ---------------------------------------------------------------------------
_DB_PATH = "synthetic_finance.db"

try:
    from synthetic_db_generator_augmented import main as _build_augmented_db  # noqa: N812
except ImportError:  # pragma: no cover – should never happen in the eval env
    _build_augmented_db = None  # type: ignore[assignment]


def _ensure_db_exists() -> None:
    """Create / refresh the augmented SQLite DB *once* at import-time."""

    if _build_augmented_db is None:  # defensive – evaluation harness guarantees import
        return
    if not Path(_DB_PATH).exists():
        _build_augmented_db(_DB_PATH)


_ensure_db_exists()

# ---------------------------------------------------------------------------
# 2️⃣  Import the real helpers from tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402  – import after DB check
    list_restructuring_programs,
    list_years_with_charges,
    get_charge_breakdown,
    sum_numbers,
    get_total_restructuring_charges,
    get_financial_metric,
    get_diluted_eps,
    get_operating_income,
    compute_square_ratio,
    multiply,
    round_to_single_decimal,
)

###############################################################################
# 3️⃣  Wrapper functions – every one bears a proper Google-style docstring     #
###############################################################################


@_make_tool
def list_restructuring_programs_tool() -> List[str]:
    """Return the names of every restructuring programme in the database.

    Returns:
        A list of programme names sorted alphabetically.
    """

    return list_restructuring_programs()


@_make_tool
def list_years_with_charges_tool(program_name: str) -> List[int]:
    """List fiscal years that contain charge rows for *program_name*.

    Args:
        program_name: Exact name of the restructuring programme (case-sensitive).

    Returns:
        A sorted list of fiscal years (integers).
    """

    return list_years_with_charges(program_name)


@_make_tool
def get_charge_breakdown_tool(program_name: str, year: int) -> List[Tuple[str, float]]:
    """Return cost-category breakdown of charges for a programme/year.

    Args:
        program_name: Name of the restructuring programme.
        year: Fiscal year of interest (e.g. 2009).

    Returns:
        A list of tuples ``(category_name, amount_million)``.
    """

    return get_charge_breakdown(program_name, year)


@_make_tool
def sum_numbers_tool(values: List[float]) -> float:
    """Return the arithmetic sum of *values*.

    Args:
        values: List of numeric values (floats or ints).

    Returns:
        Sum of the input numbers as a float.
    """

    return sum_numbers(values)


@_make_tool
def get_total_restructuring_charges_tool(program_name: str, year: int) -> float:
    """Shortcut to obtain the *total* restructuring charges for a programme & year.

    Args:
        program_name: Name of the restructuring programme.
        year: Fiscal year (e.g. 2010).

    Returns:
        Total restructuring and integration charges (in million USD) as a float.
    """

    return get_total_restructuring_charges(program_name, year)


@_make_tool
def get_financial_metric_tool(metric_name: str, year: int) -> float:
    """Retrieve an arbitrary financial metric for a given year.

    Args:
        metric_name: Metric key, e.g. ``"diluted_earnings_per_share"``.
        year: Fiscal year.

    Returns:
        Numeric value of the metric as a float.
    """

    return get_financial_metric(metric_name, year)


@_make_tool
def get_diluted_eps_tool(year: int) -> float:
    """Return the diluted earnings-per-share (EPS) for *year*.

    Args:
        year: Fiscal year.

    Returns:
        Diluted EPS value as a float.
    """

    return get_diluted_eps(year)


@_make_tool
def get_operating_income_tool(year: int) -> float:
    """Fetch operating income (in million USD) for *year* – distractor metric.

    Args:
        year: Fiscal year.

    Returns:
        Operating income as a float.
    """

    return get_operating_income(year)


@_make_tool
def compute_square_ratio_tool(numerator: float, denominator: float) -> float:
    """Compute the square of a ratio: ``(numerator / denominator)²``.

    Args:
        numerator: Numerator of the ratio.
        denominator: Denominator of the ratio (must be non-zero).

    Returns:
        The squared ratio as a float.
    """

    return compute_square_ratio(numerator, denominator)


@_make_tool
def multiply_tool(a: float, b: float) -> float:
    """Multiply two numbers.

    Args:
        a: First factor.
        b: Second factor.

    Returns:
        Product ``a × b``.
    """

    return multiply(a, b)


@_make_tool
def round_to_single_decimal_tool(value: float) -> float:
    """Round *value* to a single decimal place.

    Args:
        value: Number to round.

    Returns:
        Rounded number with one decimal place.
    """

    return round_to_single_decimal(value)

# ---------------------------------------------------------------------------
# 4️⃣  Aggregate all wrappers into the TOOLS list expected by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_restructuring_programs_tool,
    list_years_with_charges_tool,
    get_charge_breakdown_tool,
    sum_numbers_tool,
    get_total_restructuring_charges_tool,
    get_financial_metric_tool,
    get_diluted_eps_tool,
    get_operating_income_tool,
    compute_square_ratio_tool,
    multiply_tool,
    round_to_single_decimal_tool,
]