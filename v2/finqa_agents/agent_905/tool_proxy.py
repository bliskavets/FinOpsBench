from __future__ import annotations

"""tool_proxy.py

Expose the helper functions in ``tools_augmented.py`` as *smolagents* tools so
that the generic ``agent_runner.py`` example can simply import a single list
named ``TOOLS``.

Each decorated function **must** contain a full Google-style docstring (with
`Args:` / `Returns:` sections) because *smolagents* automatically converts the
function-signature + docstring into a JSON schema that the LLM can read.  A
missing argument description will raise a ``DocstringParsingException`` – the
very error we are fixing here.
"""

from typing import List, Optional, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_year_id,
    get_operating_lease_payment_by_year_id,
    get_category_id,
    get_total_future_payments_for_category,
    # -- distractors ----------------------------------------------------
    get_finance_lease_payment_by_year_id,
    list_all_year_labels,
    list_lease_categories,
    get_notes_receivable,
)

###############################################################################
# Core tools – required to solve the target question
###############################################################################


@_make_tool
def get_year_id_tool(year_label: str) -> Optional[int]:
    """Translate a textual year label (e.g. "2016", "thereafter") into its
    internal numeric identifier stored in the database.

    Args:
        year_label: Year as it appears in the SEC filing (e.g. "2016").

    Returns:
        The corresponding integer ``id`` or ``None`` if the year is absent in
        the database.
    """

    return get_year_id(year_label)


@_make_tool
def get_operating_lease_payment_by_year_id_tool(year_id: int) -> Optional[int]:
    """Return the operating-lease payment (in thousands of USD) for a *year_id*.

    Args:
        year_id: Numeric identifier obtained via ``get_year_id_tool``.

    Returns:
        The payment amount for that year or ``None`` if no record exists.
    """

    return get_operating_lease_payment_by_year_id(year_id)


@_make_tool
def get_category_id_tool(category_name: str) -> Optional[int]:
    """Look up the numeric identifier for a lease category (e.g. "operating").

    Args:
        category_name: Human-readable category name such as "operating",
            "finance" or "capital".

    Returns:
        Integer ``id`` or ``None`` if the category is not present.
    """

    return get_category_id(category_name)


@_make_tool
def get_total_future_payments_for_category_tool(category_id: int) -> Optional[int]:
    """Return the total minimum future payments for the given *category_id*.

    Args:
        category_id: Identifier obtained from ``get_category_id_tool``.

    Returns:
        Aggregate future-payments amount (in thousands of USD) or ``None`` if
        the record is missing.
    """

    return get_total_future_payments_for_category(category_id)

###############################################################################
# Supplementary / distraction tools – included to mirror tools_augmented.py
###############################################################################


@_make_tool
def get_finance_lease_payment_by_year_id_tool(year_id: int) -> Optional[int]:
    """(Distractor) Return the finance-lease payment for a specific year.

    Args:
        year_id: Numeric identifier of the year, as returned by
            ``get_year_id_tool``.

    Returns:
        Finance-lease payment amount (in thousands of USD) for the supplied
        ``year_id`` or ``None`` if it does not exist.
    """

    return get_finance_lease_payment_by_year_id(year_id)


@_make_tool
def list_all_year_labels_tool() -> List[str]:
    """Return every year label present in the database in ascending order.

    Args:
        None

    Returns:
        A list of textual year labels, e.g. `["2013", "2014", "2015", ...]`.
    """

    return list_all_year_labels()


@_make_tool
def list_lease_categories_tool() -> List[str]:
    """Return the names of all lease categories stored in the database.

    Args:
        None

    Returns:
        A list such as `["capital", "finance", "operating"]`.
    """

    return list_lease_categories()


@_make_tool
def get_notes_receivable_tool() -> List[Tuple[str, int, float]]:
    """(Irrelevant) Dump the entire *notes_receivable* table.

    Args:
        None

    Returns:
        A list of tuples with the schema ``(counterparty, principal, rate)``.
    """

    return get_notes_receivable()

###############################################################################
# Public export used by agent_runner.py
###############################################################################

TOOLS = [
    # Essential tools
    get_year_id_tool,
    get_operating_lease_payment_by_year_id_tool,
    get_category_id_tool,
    get_total_future_payments_for_category_tool,
    # Distractors (kept for parity with tools_augmented.py)
    get_finance_lease_payment_by_year_id_tool,
    list_all_year_labels_tool,
    list_lease_categories_tool,
    get_notes_receivable_tool,
]