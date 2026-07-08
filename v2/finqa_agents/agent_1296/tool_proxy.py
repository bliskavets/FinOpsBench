from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin wrapper layer that exposes every helper function in ``tools_augmented``
as a *smolagents* tool.  Each wrapper:

1. Is decorated with ``@_make_tool`` so that *smolagents* can introspect the
   signature and docstring to build the JSON schema required for tool‐calling
   chat-models.
2. Has a **fully-specified docstring** that lists *every* parameter under an
   "Args:" section and the returned value under a "Returns:" section – this is
   mandatory for *smolagents*’ schema generation.
3. Simply forwards its arguments to the underlying helper and returns the
   result unchanged.

The list ``TOOLS`` collects the wrapped callables so that
``agent_runner.py`` can import and pass them to ``ToolCallingAgent``.
"""

from typing import Dict, List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_categories,
    list_categories_for_year,
    get_category_id,
    get_summary_id,
    get_total_obligation,
    get_breakdown_amount,
    list_period_codes,
    translate_period_description,
    list_summary_ids_for_year,
    get_total_by_summary_id,
    get_breakdown_by_summary_id,
    compute_percentage,
)

###############################################################################
#                               TOOL WRAPPERS                                #
###############################################################################


@_make_tool
def list_all_categories_tool() -> List[str]:
    """Return every obligation *category* stored in the database.

    Args:
        None
    Returns:
        A list of category names present in the research database.
    """

    return list_all_categories()


@_make_tool
def list_categories_for_year_tool(fiscal_year: int) -> List[str]:
    """List obligation categories that have data for a given fiscal year.

    Args:
        fiscal_year: The fiscal year of interest (e.g. ``2011``).

    Returns:
        A list of category names (strings) for which contractual-obligation
        data exists in the specified fiscal year.
    """

    return list_categories_for_year(fiscal_year)


@_make_tool
def get_category_id_tool(category_name: str) -> Optional[int]:
    """Resolve a *category name* to its internal identifier.

    Args:
        category_name: Obligation category name (case-insensitive).

    Returns:
        The integer ``id`` of the requested category, or ``None`` if the name
        does not exist.
    """

    return get_category_id(category_name)


@_make_tool
def get_summary_id_tool(fiscal_year: int, category_name: str) -> Optional[int]:
    """Return the summary-record ID for a *(year, category)* pair.

    Args:
        fiscal_year: Fiscal year, e.g. ``2011``.
        category_name: Obligation category name (case-insensitive).

    Returns:
        The ``id`` of the matching row in *obligation_summaries*, or ``None``
        if the pair is not found.
    """

    return get_summary_id(fiscal_year, category_name)


@_make_tool
def get_total_obligation_tool(fiscal_year: int, category_name: str) -> Optional[float]:
    """Fetch the *total* contractual obligation amount (in millions).

    Args:
        fiscal_year: Fiscal year, e.g. ``2011``.
        category_name: Obligation category name (case-insensitive).

    Returns:
        The total obligation (float, millions of USD) or ``None`` if absent.
    """

    return get_total_obligation(fiscal_year, category_name)


@_make_tool
def get_breakdown_amount_tool(
    fiscal_year: int, category_name: str, period_description: str
) -> Optional[float]:
    """Retrieve the obligation amount (in millions) for a specific period.

    Args:
        fiscal_year: Fiscal year, e.g. ``2011``.
        category_name: Obligation category name (case-insensitive).
        period_description: One of ``"less than 1 year"``, ``"1-3 years"``,
            ``"4-5 years"`` or ``"over 5 years"`` (case-insensitive).

    Returns:
        The obligation amount (float, millions) due in the requested period, or
        ``None`` if the record does not exist.
    """

    return get_breakdown_amount(fiscal_year, category_name, period_description)


@_make_tool
def list_period_codes_tool() -> Dict[str, str]:
    """Return a mapping from period description to internal period code.

    Args:
        None
    Returns:
        A dictionary such as ``{"less than 1 year": "LT1", ...}``.
    """

    return list_period_codes()


@_make_tool
def translate_period_description_tool(description: str) -> Optional[str]:
    """Translate a human period description into the internal code.

    Args:
        description: Human-readable description (e.g. ``"1-3 years"``).

    Returns:
        The corresponding period code (``"LT1"``, ``"Y1_3"`` …) or ``None`` if
        the description is invalid.
    """

    return translate_period_description(description)


@_make_tool
def list_summary_ids_for_year_tool(fiscal_year: int) -> List[int]:
    """List every summary-record ID that belongs to ``fiscal_year``.

    Args:
        fiscal_year: Fiscal year, e.g. ``2011``.

    Returns:
        A list of integers – the ``id`` values from *obligation_summaries*.
    """

    return list_summary_ids_for_year(fiscal_year)


@_make_tool
def get_total_by_summary_id_tool(summary_id: int) -> Optional[float]:
    """Fetch the *total* obligation (in millions) for a summary record.

    Args:
        summary_id: Primary-key value from *obligation_summaries*.

    Returns:
        Total obligation amount (float, millions) or ``None`` if not found.
    """

    return get_total_by_summary_id(summary_id)


@_make_tool
def get_breakdown_by_summary_id_tool(summary_id: int, period_code: str) -> Optional[float]:
    """Fetch the obligation amount for *(summary_id, period_code)*.

    Args:
        summary_id: Primary-key value from *obligation_summaries*.
        period_code: Internal code – one of ``"LT1"``, ``"Y1_3"``,
            ``"Y4_5"`` or ``"GT5"``.

    Returns:
        The obligation amount (float, millions) or ``None`` if missing.
    """

    return get_breakdown_by_summary_id(summary_id, period_code)


@_make_tool
def compute_percentage_tool(part: float, whole: float, precision: int = 1) -> Optional[str]:
    """Return *part / whole* formatted as a percentage string.

    Args:
        part: Numerator in the percentage calculation.
        whole: Denominator in the percentage calculation.
        precision: Number of decimal places (default **1**).

    Returns:
        A string such as ``"21.3%"`` when inputs are valid, otherwise ``None``.
    """

    return compute_percentage(part, whole, precision)


###############################################################################
#                              TOOL REGISTRY                                 #
###############################################################################

TOOLS = [
    list_all_categories_tool,
    list_categories_for_year_tool,
    get_category_id_tool,
    get_summary_id_tool,
    get_total_obligation_tool,
    get_breakdown_amount_tool,
    list_period_codes_tool,
    translate_period_description_tool,
    list_summary_ids_for_year_tool,
    get_total_by_summary_id_tool,
    get_breakdown_by_summary_id_tool,
    compute_percentage_tool,
]