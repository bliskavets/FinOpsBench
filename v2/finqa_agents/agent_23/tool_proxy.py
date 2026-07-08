from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Public *tool proxy* module that exposes the exact same helper functions that
exist in ``tools_augmented.py`` – only now wrapped with the ``@tool`` decorator
from HuggingFace’s *smolagents* library so that they can be consumed by a
``ToolCallingAgent``.

The module must define a top-level variable ``TOOLS`` – a list containing *all*
wrapped tool objects – because ``agent_runner.py`` expects to import it.
"""

from typing import Any, Dict, List, Optional

from smolagents.tools import tool as _make_tool  # type: ignore

from tools_augmented import (
    list_transaction_categories,
    get_category_code_by_keyword,
    get_notional_by_year_and_code,
    get_other_metrics_for_year,  # distractor – still exposed for completeness
)

###############################################################################
# 1. Wrap every helper in a smolagents-compatible @tool decorator
###############################################################################


@_make_tool
def list_transaction_categories_tool() -> List[Dict[str, Any]]:  # type: ignore[name-defined]
    """Retrieve every transaction category that exists in the dataset.

    Returns:
        List[Dict[str, Any]]: Each dict contains ``category_id``, ``code`` and
        ``description`` keys.
    """

    return list_transaction_categories()


@_make_tool
def get_category_code_by_keyword_tool(keyword: str) -> Optional[str]:  # type: ignore[name-defined]
    """Find the *code* of the first transaction category whose description contains *keyword*.

    Args:
        keyword: Case-insensitive substring to search for (e.g. "purchase").

    Returns:
        Optional[str]: Matching category code such as ``"PUR"`` – or ``None``
        if no match is found.
    """

    return get_category_code_by_keyword(keyword)


@_make_tool
def get_notional_by_year_and_code_tool(year: int, code: str) -> Optional[float]:  # type: ignore[name-defined]
    """Return the notional amount for a given *year* and transaction *code*.

    Args:
        year: Calendar year (e.g. 2003).
        code: Category code obtained via :pyfunc:`get_category_code_by_keyword_tool`.

    Returns:
        Optional[float]: Notional amount in **US$ billions** or ``None`` if the
        row does not exist.
    """

    return get_notional_by_year_and_code(year, code)


@_make_tool
def get_other_metrics_for_year_tool(year: int) -> List[Dict[str, Any]]:  # type: ignore[name-defined]
    """Return miscellaneous metrics for the provided *year* (mostly irrelevant).

    Args:
        year: Calendar year for which to obtain assorted metrics.

    Returns:
        List[Dict[str, Any]]: Each dict contains keys like ``metric_name`` and
        ``metric_value``.
    """

    return get_other_metrics_for_year(year)


###############################################################################
# 2. Aggregate all wrapped tools into the TOOLS list required by agent_runner
###############################################################################

TOOLS = [
    list_transaction_categories_tool,
    get_category_code_by_keyword_tool,
    get_notional_by_year_and_code_tool,
    get_other_metrics_for_year_tool,  # distractor
]

__all__ = ["TOOLS"]