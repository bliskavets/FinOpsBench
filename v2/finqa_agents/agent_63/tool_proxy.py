from __future__ import annotations
"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions defined in ``tools_augmented.py`` as *smolagents*
Tools so that they can be called by the LLM-driven agent inside
``agent_runner.py``.

The *only* requirement is that every wrapped callable has a docstring that
follows a style understood by *smolagents* (Google/NumPy style with explicit
``Args``/``Returns`` sections).  Without properly-documented parameters the
library raises a ``DocstringParsingException`` when it tries to auto-generate
an OpenAI-compatible JSON schema for the tool.

This file therefore mirrors the full surface of ``tools_augmented.py`` but
adds complete docstrings for the two distractor helpers that were previously
missing argument descriptions.
"""
from typing import List, Tuple

# ---------------------------------------------------------------------------
# External dependency – provided by the execution environment
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – installed in eval env
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers we want to expose
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_business_units,
    get_expense_for_unit,
    get_expenses_by_category_year,
    aggregate_amounts,
    compute_percent_change,
    # Distractors
    get_currency_rate,
    convert_to_usd,
)

###############################################################################
# Core analytic tools
###############################################################################


@_make_tool
def list_business_units_tool(company: str = "Zimmer Holdings Inc.") -> List[str]:
    """Return every business unit that belongs to *company*.

    Args:
        company: Legal name of the company to query.  Defaults to
            "Zimmer Holdings Inc.".

    Returns:
        A list of business-unit names ordered by their internal id values.
    """

    return list_business_units(company)


@_make_tool
def get_expense_for_unit_tool(unit_name: str, category_name: str, year: int) -> float:
    """Retrieve a single expense value (in millions of USD).

    Args:
        unit_name: Name of the business unit (e.g. "Corporate").
        category_name: Expense category (e.g. "information technology integration").
        year: Four-digit fiscal year (e.g. 2007).

    Returns:
        The requested amount expressed in **millions** of U.S. dollars.
    """

    return float(get_expense_for_unit(unit_name, category_name, year))


@_make_tool
def get_expenses_by_category_year_tool(category_name: str, year: int) -> List[Tuple[str, float]]:
    """Return every (business_unit, amount) record for *category_name* in *year*.

    Args:
        category_name: Expense category of interest.
        year: Fiscal year.

    Returns:
        A list of tuples ``(business_unit_name, amount_millions)`` where the
        amount is in millions of USD.
    """

    return get_expenses_by_category_year(category_name, year)


@_make_tool
def aggregate_amounts_tool(numbers: List[float]) -> float:
    """Sum the numbers provided.

    Args:
        numbers: List of floating-point values.

    Returns:
        The arithmetic sum of *numbers* as a ``float``.
    """

    return aggregate_amounts([float(x) for x in numbers])


@_make_tool
def compute_percent_change_tool(old_value: float, new_value: float) -> float:
    """Compute ``((old_value − new_value) / new_value) * 100``.

    Args:
        old_value: Numeric value for the earlier period.
        new_value: Numeric value for the later period (denominator).

    Returns:
        Percent change expressed as a floating-point number where a positive
        result indicates a decrease from *new_value* to *old_value*.
    """

    return compute_percent_change(old_value, new_value)

###############################################################################
# Distractor / supplementary tools – not needed for the optimal chain of
# reasoning but exposed so the agent sees the full environment.
###############################################################################


@_make_tool
def get_currency_rate_tool(currency: str, year: int) -> float:
    """Return the stored FX rate for *currency* in *year*.

    Args:
        currency: ISO 4217 currency code (e.g., "EUR", "JPY").
        year: Four-digit fiscal year for which the rate is requested.

    Returns:
        The number of *currency* units equivalent to one U.S. dollar for the
        specified year.
    """

    return get_currency_rate(currency, year)


@_make_tool
def convert_to_usd_tool(amount_local: float, currency: str, year: int) -> float:
    """Convert a local-currency amount into U.S. dollars.

    Args:
        amount_local: Monetary amount denominated in *currency* units.
        currency: ISO 4217 currency code (e.g., "EUR").
        year: Fiscal year whose FX rate should be used for the conversion.

    Returns:
        The equivalent amount expressed in U.S. dollars.
    """

    return convert_to_usd(amount_local, currency, year)

# ---------------------------------------------------------------------------
# Public list imported by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_business_units_tool,
    get_expense_for_unit_tool,
    get_expenses_by_category_year_tool,
    aggregate_amounts_tool,
    compute_percent_change_tool,
    # Distractors
    get_currency_rate_tool,
    convert_to_usd_tool,
]
