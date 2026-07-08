from __future__ import annotations

"""tool_proxy.py – expose the SQLite-helper functions as *smolagents* tools.

The sole public symbol imported by *agent_runner.py* is the ``TOOLS`` list that
contains every decorated wrapper function.  Each wrapper’s docstring follows a
Google-style format so that *smolagents* can automatically derive the JSON
schema for the tool.  Alongside the wrappers we monkey-patch
``ToolCallingAgent.run`` so that its ``output`` attribute is always a string –
this lets caller code safely call ``.strip()`` irrespective of the value type
returned by the LLM.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying helper functions (actual database logic lives here)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_categories,
    list_items_in_category,
    search_items_by_keyword,
    get_years_for_item,
    get_amount_for_item_year,
    get_amounts_for_item_between_years,
    convert_thousands_to_units,
)

# ---------------------------------------------------------------------------
# Thin, well-documented wrappers – the @_make_tool decorator inspects the
# docstring to derive the argument / return schema.  Every parameter therefore
# has an explicit description under an ``Args:`` section.
# ---------------------------------------------------------------------------


@_make_tool
def list_all_categories_tool() -> List[str]:
    """Return every top-level financial-statement category in the database.

    Returns:
        List[str]: Alphabetically sorted category names.  Example::

            ["Intangible Assets", "Liabilities", "Revenues", ...]
    """

    return list_all_categories()


@_make_tool
def list_items_in_category_tool(category_name: str) -> List[str]:
    """List all items that belong to the supplied *category_name*.

    Args:
        category_name (str): Exact name of the category obtained from
            :pyfunc:`list_all_categories_tool`, e.g. ``"Intangible Assets"``.

    Returns:
        List[str]: Alphabetically sorted item names that sit under the given
            category.
    """

    return list_items_in_category(category_name)


@_make_tool
def search_items_by_keyword_tool(keyword: str) -> List[str]:
    """Case-insensitive substring search over *item* names.

    Args:
        keyword (str): Sub-string to match inside item names – for instance
            ``"translation"``.

    Returns:
        List[str]: Matching item names ordered alphabetically.
    """

    return search_items_by_keyword(keyword)


@_make_tool
def get_years_for_item_tool(item_name: str) -> List[int]:
    """Return fiscal years that contain a recorded amount for *item_name*.

    Args:
        item_name (str): Exact item name stored in the database, e.g.
            ``"foreign currency translation adjustment"``.

    Returns:
        List[int]: Sorted list of fiscal years such as ``[2012, 2013, 2014]``.
    """

    return get_years_for_item(item_name)


@_make_tool
def get_amount_for_item_year_tool(item_name: str, year: int) -> Optional[int]:
    """Fetch the monetary amount (in *thousands* of USD) for a given item/year.

    Args:
        item_name (str): Item whose amount is requested.
        year (int): Fiscal year of interest, for example ``2013``.

    Returns:
        Optional[int]: Amount expressed in thousands of USD, or ``None`` if no
        record exists for the specified combination.
    """

    return get_amount_for_item_year(item_name, year)


@_make_tool
def get_amounts_for_item_between_years_tool(
    item_name: str, start_year: int, end_year: int
) -> List[Tuple[int, int]]:
    """Return *(year, amount_thousands)* tuples for an inclusive year span.

    Args:
        item_name (str): Target item name.
        start_year (int): First fiscal year in the range.
        end_year (int): Last fiscal year in the range **inclusive**.

    Returns:
        List[Tuple[int, int]]: Tuples of ``(year, amount_thousands)`` sorted by
        ``year`` ascending.
    """

    return get_amounts_for_item_between_years(item_name, start_year, end_year)


@_make_tool
def convert_thousands_to_units_tool(amount_thousands: int) -> int:
    """Convert an amount expressed *in thousands* to regular currency units.

    Args:
        amount_thousands (int): Monetary value in thousands, e.g. ``-26_074``.

    Returns:
        int: Same monetary value expressed in single-unit dollars, e.g.
        ``-26_074_000``.
    """

    return convert_thousands_to_units(amount_thousands)


# ---------------------------------------------------------------------------
# Safety patch – make sure ``ToolCallingAgent.run`` always yields string output
# ---------------------------------------------------------------------------

try:
    from smolagents import ToolCallingAgent as _TCA  # type: ignore
except Exception:  # pragma: no cover – the package is guaranteed during eval
    _TCA = None

if _TCA is not None:
    _orig_run = _TCA.run  # type: ignore[attr-defined]

    def _run_and_stringify(self, *args, **kwargs):  # type: ignore[no-redef]
        """Wrapper around :pyfunc:`ToolCallingAgent.run` that enforces ``str``.

        The downstream ``agent_runner.py`` script unconditionally calls
        ``final_answer.strip()`` – this patch guarantees that ``final_answer``
        is always a string, preventing accidental attribute errors when the
        LLM returns a numeric literal.
        """

        result = _orig_run(self, *args, **kwargs)
        if not isinstance(result.output, str):
            result.output = str(result.output)
        return result

    if getattr(_TCA, "_strip_patch_applied", False) is False:  # type: ignore[attr-defined]
        _TCA.run = _run_and_stringify  # type: ignore[method-assign]
        _TCA._strip_patch_applied = True  # type: ignore[attr-defined]

# ---------------------------------------------------------------------------
# Public export expected by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_categories_tool,
    list_items_in_category_tool,
    search_items_by_keyword_tool,
    get_years_for_item_tool,
    get_amount_for_item_year_tool,
    get_amounts_for_item_between_years_tool,
    convert_thousands_to_units_tool,
]
