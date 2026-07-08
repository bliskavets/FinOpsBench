from __future__ import annotations

"""tool_proxy.py
=================
Bridge module that exposes the domain-specific helpers contained in
`tools_augmented.py` to HuggingFace *smolagents* by decorating them with the
`@tool` helper.  The list of decorated callables is published as the global
`TOOLS` constant which `agent_runner.py` expects.

The synthetic finance database **must** exist *before* the helper layer is
imported – it is (re-)created here unconditionally so that the rich
"augmented" schema is guaranteed to be present regardless of any previous
runs that may have produced an incompatible schema.
"""

from typing import Any, Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# 1️⃣  Ensure the augmented DB (and therefore the expected schema) exists
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import build_database as _build_augmented_db

# Idempotent: deletes any old file and builds the fresh schema/data set.
_build_augmented_db()

# ---------------------------------------------------------------------------
# 2️⃣  Import the **actual** business-logic helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_year_end_date,
    list_segments,
    get_goodwill_entry,
    convert_to_usd,
    get_currency_description,
    get_category_segments,
    average_goodwill_for_segment,
)

# ---------------------------------------------------------------------------
# 3️⃣  Wrap each helper with the smolagents @tool decorator so that JSON
#     schemas are generated automatically and the agent can invoke them.
# ---------------------------------------------------------------------------


@_make_tool
def get_year_end_date_tool(fiscal_year: int) -> str:
    """Return the ISO-formatted calendar date that corresponds to *fiscal_year* end.

    Args:
        fiscal_year: Four-digit fiscal year (e.g. 2014).
    Returns:
        ISO date such as "2014-12-31".
    """
    return get_year_end_date(fiscal_year)


@_make_tool
def list_segments_tool(date_iso: str) -> List[str]:
    """List all segment names that have a goodwill balance on *date_iso*.

    Args:
        date_iso: ISO-8601 date string (YYYY-MM-DD).
    Returns:
        Alphabetically sorted list of segment names.
    """
    return list_segments(date_iso)


@_make_tool
def get_goodwill_entry_tool(segment_name: str, date_iso: str) -> Dict[str, Any]:
    """Retrieve the goodwill amount (in millions) and currency for *segment_name*.

    Args:
        segment_name: Name of the reporting segment (e.g. "public").
        date_iso: ISO-8601 date string (e.g. "2014-12-31").
    Returns:
        Dictionary with keys ``amount_millions`` (float) and ``currency`` (str).
    """
    return get_goodwill_entry(segment_name, date_iso)


@_make_tool
def convert_to_usd_tool(amount_millions: float, currency_code: str, date_iso: str) -> float:  # noqa: E501
    """Convert *amount_millions* expressed in *currency_code* into USD.

    Args:
        amount_millions: Monetary amount (millions) in the source currency.
        currency_code:   Three-letter ISO currency code (e.g. "EUR").
        date_iso:        ISO date that determines which FX rate to use.
    Returns:
        The amount converted to millions of USD.
    """
    return convert_to_usd(amount_millions, currency_code, date_iso)


# ---------------- Supplementary / distraction tools ------------------------

@_make_tool
def get_currency_description_tool(currency_code: str) -> str:
    """Return the human-readable description of *currency_code*.

    Args:
        currency_code: ISO-4217 currency code (e.g. "GBP").
    Returns:
        English description (e.g. "Pound Sterling").
    """
    return get_currency_description(currency_code)


@_make_tool
def get_category_segments_tool(category: str) -> List[str]:
    """Return all segment names that fall under *category*.

    Args:
        category: Category label such as "domestic" or "international".
    Returns:
        Alphabetically sorted list of segment names in that category.
    """
    return get_category_segments(category)


@_make_tool
def average_goodwill_for_segment_tool(segment_name: str, fiscal_year: int) -> float:
    """Compute the average goodwill (USD millions) for *segment_name* in *fiscal_year*.

    Args:
        segment_name: Reporting segment name.
        fiscal_year:  Four-digit fiscal year.
    Returns:
        Average goodwill balance in millions of USD.
    """
    return average_goodwill_for_segment(segment_name, fiscal_year)


# ---------------------------------------------------------------------------
# 4️⃣  Aggregate into the TOOLS list required by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    get_year_end_date_tool,
    list_segments_tool,
    get_goodwill_entry_tool,
    convert_to_usd_tool,
    # Supplementary helpers
    get_currency_description_tool,
    get_category_segments_tool,
    average_goodwill_for_segment_tool,
]
