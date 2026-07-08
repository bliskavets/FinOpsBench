from __future__ import annotations

"""
Tool-proxy layer that *wraps* the concrete helpers implemented in
``tools_augmented.py`` with HuggingFace *smolagents*' ``@tool`` decorator.

The only purpose of this file is to expose every callable as a fully-specified
JSON-schema tool so that ``agent_runner.py`` can import the list ``TOOLS`` and
hand it to a ``ToolCallingAgent``.

IMPORTANT:  *smolagents* parses the docstrings to build the JSON schema.  **All
parameters must be documented**; otherwise an exception is raised.  The
minimal yet complete Google-style docstrings below satisfy that requirement.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import real implementations from the augmented toolset                     
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_asset_classes as _list_asset_classes,
    list_calendar_years as _list_calendar_years,
    get_asset_class_id as _get_asset_class_id,
    get_year_id as _get_year_id,
    get_yearly_amount as _get_yearly_amount,
    conservative_average as _conservative_average,
    # Extras / distractors
    list_top_level_categories as _list_top_level_categories,
    get_quarterly_amount as _get_quarterly_amount,
    random_motivational_finance_quote as _random_quote,
)

# ---------------------------------------------------------------------------
# Public wrappers (decorated)                                                 
# ---------------------------------------------------------------------------

@_make_tool
def list_asset_classes(top_level_category: Optional[str] = None) -> List[str]:
    """Return asset-class names.

    Args:
        top_level_category: Optional broad category (e.g. "alternative", "liquidity").
            If provided, only asset classes belonging to that category are
            returned.  If ``None`` (default) no filtering is applied.

    Returns:
        A sorted list containing the asset-class names.
    """
    return _list_asset_classes(top_level_category)


@_make_tool
def list_calendar_years() -> List[int]:
    """Return the calendar years available in the database.

    Returns:
        A sorted list of four-digit years (e.g. ``[2015, 2016, 2017]``).
    """
    return _list_calendar_years()


@_make_tool
def get_asset_class_id(asset_name: str) -> int:
    """Translate an asset-class name to its internal identifier.

    Args:
        asset_name: Exact (case-insensitive) name such as "alternative investments".

    Returns:
        The integer surrogate key for the asset class inside the database.
    """
    return _get_asset_class_id(asset_name)


@_make_tool
def get_year_id(year: int) -> int:
    """Translate a calendar year into its internal identifier.

    Args:
        year: Four-digit calendar year (e.g. ``2017``).

    Returns:
        The integer surrogate key representing that year.
    """
    return _get_year_id(year)


@_make_tool
def get_yearly_amount(asset_class_id: int, year_id: int) -> float:
    """Retrieve the AUS amount for a given (asset, year) pair.

    Args:
        asset_class_id: Surrogate key obtained via :pyfunc:`get_asset_class_id`.
        year_id:        Surrogate key obtained via :pyfunc:`get_year_id`.

    Returns:
        The Assets-Under-Supervision value expressed in *billions* of USD.
    """
    return _get_yearly_amount(asset_class_id, year_id)


@_make_tool
def conservative_average(values: List[float]) -> int:
    """Compute the conservative average defined by management.

    Args:
        values: List of numeric values (billions) to average.

    Returns:
        The conservatively rounded average: if the arithmetic mean is an exact
        integer, subtract one; otherwise round to the nearest integer.
    """
    return _conservative_average(values)

# -------------------------- Distractor / bonus tools -----------------------

@_make_tool
def list_top_level_categories() -> List[str]:
    """Return the broad asset categories present in the DB.

    Returns:
        A sorted list of strings such as ``["alternative", "liquidity"]``.
    """
    return _list_top_level_categories()


@_make_tool
def get_quarterly_amount(asset_class_id: int, year: int, quarter: int) -> float:
    """Return quarterly AUS data (intentionally irrelevant to the main task).

    Args:
        asset_class_id: Surrogate asset-class key.
        year:           Four-digit calendar year.
        quarter:        Fiscal quarter (1, 2, 3 or 4).

    Returns:
        The quarterly AUS value in billions of USD.
    """
    return _get_quarterly_amount(asset_class_id, year, quarter)


@_make_tool
def random_motivational_finance_quote() -> str:
    """Return a random motivational finance quote.

    Returns:
        A short inspirational quote about investing or finance.
    """
    return _random_quote()

# ---------------------------------------------------------------------------
# List of tool callables expected by *agent_runner.py*                        
# ---------------------------------------------------------------------------

TOOLS = [
    list_asset_classes,
    list_calendar_years,
    get_asset_class_id,
    get_year_id,
    get_yearly_amount,
    conservative_average,
    # Distractors
    list_top_level_categories,
    get_quarterly_amount,
    random_motivational_finance_quote,
]
