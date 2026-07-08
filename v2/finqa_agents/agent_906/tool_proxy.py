"""tool_proxy.py

Expose the finance-database helper functions as *smolagents*-compatible
callable tools so that `agent_runner.py` can simply import `TOOLS` and hand
it to a `ToolCallingAgent`.
"""
from __future__ import annotations

from typing import List, Optional

# ---------------------------------------------------------------------------
# Optional dependency – the evaluation environment provides *smolagents*.
# During local/off-line tests the package might be missing, therefore we fall
# back to a no-op decorator so that the file can still be imported.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ModuleNotFoundError:  # pragma: no cover – local/offline CI support

    def _make_tool(fn):  # type: ignore
        """Fallback decorator that simply returns *fn* unchanged when the
        *smolagents* package is absent. This keeps the module importable in
        non-evaluation contexts (e.g. type-checking, unit tests).
        """

        return fn

# ---------------------------------------------------------------------------
# Domain-specific functions that query the synthetic SQLite database.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_categories,
    list_labels_for_category,
    get_category_of_label,
    get_amount_for_label_in_category,
    sum_amounts_for_category,
    compute_percentage,
    # Decoy helpers (kept to mirror the list enumerated in the system prompt)
    sum_all_proforma_maturities,
    get_nonrecourse_debt_total,
)

###############################################################################
#                          Wrap helpers with @_make_tool                      #
###############################################################################


@_make_tool
def list_categories_tool() -> List[str]:
    """Return every category present in the synthetic finance database.

    Args:
    Returns:
        A list containing each category name (e.g. "scheduled maturity").
    """

    return list_categories()


@_make_tool
def list_labels_for_category_tool(category_name: str) -> List[str]:
    """List all labels that belong to a specific category.

    Args:
        category_name: Exact name of the category whose labels should be
            returned (e.g. "scheduled maturity").
    Returns:
        A list of label strings that reside under *category_name*.
    """

    return list_labels_for_category(category_name)


@_make_tool
def get_category_of_label_tool(label: str) -> Optional[str]:
    """Find which category a particular label belongs to.

    Args:
        label: Maturity label such as "2011" or "total maturities".
    Returns:
        The category name if the label exists, otherwise ``None``.
    """

    return get_category_of_label(label)


@_make_tool
def get_amount_for_label_in_category_tool(label: str, category_name: str) -> int:
    """Return the dollar amount associated with *(label, category_name)*.

    Args:
        label: Label whose amount is sought (e.g. "2011").
        category_name: Name of the category that the *label* belongs to – this
            must match exactly (case-sensitive).
    Returns:
        The amount, expressed as an integer number of dollars.
    """

    return get_amount_for_label_in_category(label, category_name)


@_make_tool
def sum_amounts_for_category_tool(category_name: str) -> int:
    """Aggregate the dollar amounts of every row inside *category_name*.

    Args:
        category_name: Category whose rows should be summed.
    Returns:
        Total amount (in dollars) across all rows within *category_name*.
    """

    return sum_amounts_for_category(category_name)


@_make_tool
def compute_percentage_tool(part: int, whole: int, decimals: int = 1) -> str:
    """Compute *part / whole × 100* and format the result.

    Args:
        part: Numerator of the fraction.
        whole: Denominator of the fraction.
        decimals: Number of decimal places to keep in the formatted result.
    Returns:
        A percentage string (e.g. "11.7%") rounded to *decimals* places.
    """

    return compute_percentage(part, whole, decimals)


# ---------------------------- decoy tools ----------------------------------


@_make_tool
def sum_all_proforma_maturities_tool() -> int:
    """Return the total amount of *pro-forma* maturities (decoy).

    Args:
    Returns:
        Sum of the amounts recorded under the "pro-forma maturity" category.
    """

    return sum_all_proforma_maturities()


@_make_tool
def get_nonrecourse_debt_total_tool() -> int:
    """Return the aggregate non-recourse debt balance (decoy).

    Args:
    Returns:
        Sum of the amounts recorded under the "non-recourse debt" category.
    """

    return get_nonrecourse_debt_total()

###############################################################################
#                               TOOLS export                                 #
###############################################################################

TOOLS = [
    list_categories_tool,
    list_labels_for_category_tool,
    get_category_of_label_tool,
    get_amount_for_label_in_category_tool,
    sum_amounts_for_category_tool,
    compute_percentage_tool,
    # Decoys – appended to the end of the list.
    sum_all_proforma_maturities_tool,
    get_nonrecourse_debt_total_tool,
]
