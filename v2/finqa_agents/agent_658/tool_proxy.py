from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Bridge the helper functions in ``tools_augmented.py`` with HuggingFace's
*smolagents* runtime by:
1. Wrapping every callable in the @_make_tool decorator so that the agent can
   invoke them through the OpenAI function-calling interface.
2. Exporting an ordered list named ``TOOLS`` which the ``agent_runner.py``
   script imports.

Every tool *must* provide a fully-specified docstring (i.e. every argument and
return value has to be documented) because ``smolagents`` auto-generates a JSON
schema from the docstring.  Missing descriptions will trigger a
``DocstringParsingException``.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_supported_transaction_types,
    get_transaction_amount,
    compute_year_end_balance,
    compute_percentage_change,
    get_other_financial_metric,  # distractor – included per prompt
)

###############################################################################
# Core tools required to solve the valuation-allowance task
###############################################################################


@_make_tool
def list_supported_transaction_types_tool() -> List[str]:
    """Return all transaction-type *codes* stored in the database.

    Returns:
        List[str]: A **sorted** list of codes such as
            ``["DEC", "FINAL", "INC", "INIT"]``.
    """

    return list_supported_transaction_types()


@_make_tool
def get_transaction_amount_tool(year: int, txn_type_code: str) -> int:
    """Retrieve the monetary amount for a given *transaction type* and *year*.

    Args:
        year (int): Calendar year for which the amount is requested
            (e.g. ``2011``).
        txn_type_code (str): Transaction-type code such as ``"INC"``,
            ``"DEC"``, ``"INIT"`` or ``"FINAL"``.

    Returns:
        int: The signed amount expressed in **USD thousands**.  A negative
        number represents a reduction in the valuation allowance.
    """

    return get_transaction_amount(year, txn_type_code)


@_make_tool
def compute_year_end_balance_tool(year: int) -> int:
    """Return the valuation-allowance *closing* balance for the given year.

    Args:
        year (int): Calendar year (e.g. ``2012``).

    Returns:
        int: Balance at 31-December of *year* expressed in USD thousands.
    """

    return compute_year_end_balance(year)


@_make_tool
def compute_percentage_change_tool(start_value: int, end_value: int) -> float:
    """Calculate the percentage change between two monetary values.

    Args:
        start_value (int): The initial amount.
        end_value (int): The subsequent amount.

    Returns:
        float: The percentage change from *start_value* → *end_value*.
        The value is **negative** when *end_value* is smaller.
    """

    return compute_percentage_change(start_value, end_value)


###############################################################################
# Supplementary / distractor tool – exposed to mirror the original prompt
###############################################################################


@_make_tool
def get_other_financial_metric_tool(year: int, metric_name: str) -> float:  # pragma: no cover
    """Fetch an unrelated financial metric (noise) for the specified year.

    Args:
        year (int): Calendar year.
        metric_name (str): Name of the metric (e.g. ``"total_assets"``).

    Returns:
        float: The value of the requested metric.  **Not required** to solve
        the target valuation-allowance question.
    """

    return get_other_financial_metric(year, metric_name)


###############################################################################
# TOOLS list consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_supported_transaction_types_tool,
    get_transaction_amount_tool,
    compute_year_end_balance_tool,
    compute_percentage_change_tool,
    get_other_financial_metric_tool,  # distractor
]
