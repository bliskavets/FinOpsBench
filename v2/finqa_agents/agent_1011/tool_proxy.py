from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Public *tool wrapper* layer for the synthetic-finance environment.
Each callable exposed here is decorated with `@tool` from HuggingFace’s
*smolagents* so that the library can automatically derive the JSON schema
needed for structured tool calling.

IMPORTANT:  *smolagents* requires Google-style docstrings.  Every argument
listed in the function signature **must** be documented under an "Args:" block
and the return value under a "Returns:" block.  If a parameter description is
missing the library will raise `DocstringParsingException` at import time –
this is exactly what happened in the previous run.

The real business logic lives in ``tools_augmented.py``; this file is just a
thin, well-documented proxy that makes those functions available to the LLM
agent.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import *raw* functions that interact with the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_company_names,
    list_lease_names_for_company,
    get_total_future_minimum_lease_payments,
    get_interest_component_of_lease,
    compute_percentage,
    get_present_value_of_lease,  # decoy / distraction
)

###############################################################################
# Tool wrappers – ONLY surface visible to the LLM                           #
###############################################################################


@_make_tool
def list_all_company_names_tool() -> List[str]:
    """Return the name of every company contained in the synthetic database.

    Args:
        None

    Returns:
        List[str]: Alphabetically-sorted list with all company names.
    """

    return list_all_company_names()


@_make_tool
def list_lease_names_for_company_tool(company_name: str) -> List[str]:
    """List the lease records that belong to a particular company.

    Args:
        company_name (str): Exact (case-insensitive) name of the company whose
            lease titles should be returned.

    Returns:
        List[str]: Alphabetically-sorted lease names for ``company_name``.
    """

    return list_lease_names_for_company(company_name)


@_make_tool
def get_total_future_minimum_lease_payments_tool(company_name: str, lease_name: str) -> int:
    """Fetch *total* future minimum lease payments for a given lease.

    Args:
        company_name (str): Company that owns the lease.
        lease_name   (str): Exact lease identifier / title.

    Returns:
        int: Total future minimum lease payments expressed in **thousands** of
        U.S. dollars.
    """

    return get_total_future_minimum_lease_payments(company_name, lease_name)


@_make_tool
def get_interest_component_of_lease_tool(company_name: str, lease_name: str) -> int:
    """Fetch the *interest* component embedded in the lease’s payments.

    Args:
        company_name (str): Company that owns the lease.
        lease_name   (str): Exact lease identifier / title.

    Returns:
        int: Interest portion of the future minimum lease payments expressed
        in **thousands** of U.S. dollars.
    """

    return get_interest_component_of_lease(company_name, lease_name)


@_make_tool
def compute_percentage_tool(part: float, whole: float, precision: int = 1) -> str:
    """Compute ``part / whole`` as a formatted percentage string.

    Args:
        part (float): Numerator of the percentage calculation.
        whole (float): Denominator of the percentage calculation.
        precision (int, optional): Number of decimal places. Defaults to ``1``.

    Returns:
        str: Percentage formatted according to ``precision`` and suffixed with
        a '%', e.g. "44.4%".
    """

    return compute_percentage(part, whole, precision)


###############################################################################
# Extra / decoy tool – not required for the optimal reasoning path           #
###############################################################################


@_make_tool
def get_present_value_of_lease_tool(company_name: str, lease_name: str) -> int:
    """Return the present value of net minimum lease payments (decoy).

    Args:
        company_name (str): Company that owns the lease.
        lease_name   (str): Exact lease identifier / title.

    Returns:
        int: Present value expressed in **thousands** of U.S. dollars.
    """

    return get_present_value_of_lease(company_name, lease_name)


# ---------------------------------------------------------------------------
# Public export – list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_company_names_tool,
    list_lease_names_for_company_tool,
    get_total_future_minimum_lease_payments_tool,
    get_interest_component_of_lease_tool,
    compute_percentage_tool,
    get_present_value_of_lease_tool,  # decoy
]
