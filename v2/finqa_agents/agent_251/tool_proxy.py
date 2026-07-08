from __future__ import annotations

"""tool_proxy.py
=================
Expose the toolbox that *agent_runner.py* expects.  Each wrapper below
simply re-exports an underlying helper from *tools_augmented.py* but is
annotated with `@_make_tool` so the *smolagents* framework can recognise it
as an invocable tool.  The collection is gathered in the ``TOOLS`` list at
bottom which is what ``agent_runner.py`` imports.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain primitives (actual business logic lives here)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_year_id,
    get_category_id,
    get_excluded_shares_million,
    compute_absolute_difference,
    list_all_years,
    list_categories,
    sample_random_exclusion_note,
    get_exclusion_record,
)

###############################################################################
# Tool wrappers – each sporting a Google-style docstring for schema auto-gen  #
###############################################################################


@_make_tool
def get_year_id_tool(year: int) -> int:
    """Return the internal database identifier corresponding to *year*.

    Args:
        year: Calendar year such as ``2016``.

    Returns:
        Surrogate primary-key (integer) used inside the database for this year.
    """

    return get_year_id(year)


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Translate a share *category_name* to its internal identifier.

    Args:
        category_name: Human-readable category label, e.g. ``"Restricted"``.

    Returns:
        Integer primary-key for the supplied category.
    """

    return get_category_id(category_name)


@_make_tool
def get_excluded_shares_million_tool(year_id: int, category_id: int) -> float:
    """Look up how many shares (in millions) were excluded for a (year,category).

    Args:
        year_id: ID from ``fiscal_years`` table.
        category_id: ID from ``share_categories`` table.

    Returns:
        Excluded shares expressed in *millions*.
    """

    return get_excluded_shares_million(year_id, category_id)


@_make_tool
def compute_absolute_difference_tool(value_a: float, value_b: float) -> float:
    """Compute ``|value_a – value_b|`` rounded to one decimal place.

    Args:
        value_a: First numeric operand.
        value_b: Second numeric operand.

    Returns:
        Absolute difference rounded to 0.1 precision.
    """

    return compute_absolute_difference(value_a, value_b)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools (not essential but surfaced anyway)      
# ---------------------------------------------------------------------------


@_make_tool
def list_all_years_tool() -> List[int]:
    """List every fiscal year present in the database (ascending order)."""

    return list_all_years()


@_make_tool
def list_categories_tool() -> List[str]:
    """Return all share-category names sorted alphabetically."""

    return list_categories()


@_make_tool
def sample_random_exclusion_note_tool() -> str:
    """Fetch a random, irrelevant *note* from the ``exclusions_meta`` table."""

    note = sample_random_exclusion_note()
    return note if note is not None else ""


@_make_tool
def get_exclusion_record_tool(year: int, category_name: str) -> Tuple[int, str, float]:
    """Convenience wrapper combining multiple primitive look-ups.

    Args:
        year: Calendar year of interest (e.g. ``2015``).
        category_name: Share-category label (e.g. ``"Restricted"``).

    Returns:
        Tuple ``(year, category_name, excluded_shares_million)``.

    Raises:
        ValueError: If the (year, category) combination does not exist.
    """

    record = get_exclusion_record(year, category_name)
    if record is None:
        raise ValueError("No matching exclusion record found for the provided inputs.")
    return record


# ---------------------------------------------------------------------------
# Aggregate – the list imported by *agent_runner.py*                         
# ---------------------------------------------------------------------------

TOOLS = [
    get_year_id_tool,
    get_category_id_tool,
    get_excluded_shares_million_tool,
    compute_absolute_difference_tool,
    list_all_years_tool,
    list_categories_tool,
    sample_random_exclusion_note_tool,
    get_exclusion_record_tool,
]
