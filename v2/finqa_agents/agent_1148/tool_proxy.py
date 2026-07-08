from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the domain-specific helpers implemented in *tools_augmented.py* as
proper *smolagents* tools so that they can be consumed by **agent_runner.py**.

Important:  *smolagents* validates the docstring of every tool function and
expects every argument to be explicitly documented.  The first attempt failed
because one of the parameter descriptions was missing; this version adds full
Google-style docstrings for *all* wrapper functions so that JSON-schema
extraction succeeds.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_category_names,
    list_aliases_for_category,
    resolve_category_alias,
    list_available_period_labels,
    get_commitment_amount,
    get_total_commitment_for_category,
    compute_period_percentage,
    get_fx_rate_for_year,  # distractor – not required for the optimal plan
)

###############################################################################
# Core tools – required to solve the target question
###############################################################################


@_make_tool
def list_all_category_names_tool() -> List[str]:
    """Return every canonical payment-commitment category stored in the DB.

    Args:
        None

    Returns:
        A list of canonical category names ordered alphabetically.
    """

    return list_all_category_names()


@_make_tool
def list_aliases_for_category_tool(category_name: str) -> List[str]:
    """List every textual alias recorded for *category_name*.

    Args:
        category_name: The canonical category name whose aliases should be
            returned.

    Returns:
        A list of alias strings associated with *category_name* (including the
        canonical name itself if it is stored as an alias).
    """

    return list_aliases_for_category(category_name)


@_make_tool
def resolve_category_alias_tool(alias: str) -> str:
    """Resolve *alias* (or the canonical name itself) to the canonical category.

    Args:
        alias: Any recognised textual alias or the canonical category name.

    Returns:
        The canonical category name that *alias* maps to.
    """

    return resolve_category_alias(alias)


@_make_tool
def list_available_period_labels_tool() -> List[str]:
    """Return the period labels recognised by the commitments database.

    Args:
        None

    Returns:
        A list of period-label strings (e.g., "2019", "total") in insertion
        order.
    """

    return list_available_period_labels()


@_make_tool
def get_commitment_amount_tool(category_or_alias: str, period_label: str) -> float:
    """Retrieve the commitment amount for *(category_or_alias, period_label)*.

    Args:
        category_or_alias: The canonical category name or any recognised alias.
        period_label: A period label such as "2019", "2020-2021" or "total".

    Returns:
        The corresponding commitment amount expressed in **millions of USD**.
    """

    return get_commitment_amount(category_or_alias, period_label)


@_make_tool
def get_total_commitment_for_category_tool(category_or_alias: str) -> float:
    """Convenience wrapper that fetches the *total* commitment for a category.

    Args:
        category_or_alias: Canonical category name or any recognised alias.

    Returns:
        The *total* commitment amount for the category (millions of USD).
    """

    return get_total_commitment_for_category(category_or_alias)


@_make_tool
def compute_period_percentage_tool(
    category_or_alias: str,
    numerator_period: str,
    denominator_period: str = "total",
    round_to: int = 2,
) -> float:
    """Compute (numerator_period ÷ denominator_period) × 100 for a category.

    Args:
        category_or_alias: Canonical category name or any recognised alias.
        numerator_period: The period label used as the numerator (e.g., "2019").
        denominator_period: The period label used as the denominator. Defaults
            to "total".
        round_to: Number of decimal places to round the result to. Defaults to
            2.

    Returns:
        The calculated percentage rounded to *round_to* decimal places.
    """

    return compute_period_percentage(
        category_or_alias,
        numerator_period,
        denominator_period,
        round_to,
    )

###############################################################################
# Supplementary / distraction tool – not required for the optimal solution
###############################################################################


@_make_tool
def get_fx_rate_for_year_tool(currency: str, year: int) -> float:
    """Return the historical FX rate (included mainly as a distractor).

    Args:
        currency: ISO-4217 currency code (e.g., "EUR", "JPY").
        year: Four-digit calendar year (e.g., 2020).

    Returns:
        The FX rate stored in the database for *(currency, year)*.
    """

    return get_fx_rate_for_year(currency, year)


###############################################################################
# Public export – list imported by *agent_runner.py*
###############################################################################

TOOLS = [
    list_all_category_names_tool,
    list_aliases_for_category_tool,
    resolve_category_alias_tool,
    list_available_period_labels_tool,
    get_commitment_amount_tool,
    get_total_commitment_for_category_tool,
    compute_period_percentage_tool,
    get_fx_rate_for_year_tool,  # distractor
]
