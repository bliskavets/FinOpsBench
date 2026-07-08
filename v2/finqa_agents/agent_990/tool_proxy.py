from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions defined in *tools_augmented.py*
so that they can be called by a HuggingFace *smolagents* agent.

Each helper is wrapped with `@tool`, which requires a **parsable docstring** –
that means every function **must** document *all* its parameters and its
return value.  Failure to do so causes the JSON-schema generation inside
*smolagents* to break (see the traceback in the prompt).

The wrapped callables are gathered into the `TOOLS` list which
`agent_runner.py` imports directly.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Business-logic helpers implemented in the synthetic toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id_by_name,
    list_fvo_years_for_company,
    get_fvo_total,
    get_fvo_component_breakdown,
    list_companies,
    sample_misc_transaction_pnl,
)

###############################################################################
#                               CORE TOOLS                                    #
###############################################################################


@_make_tool
def get_company_id_by_name_tool(company_name: str) -> int:
    """Return the database identifier associated with *company_name*.

    Args:
        company_name: The exact, case-sensitive name of the company
            (e.g. "Goldman Sachs").

    Returns:
        The integer `company_id` that the database uses internally for the
        supplied company.
    """

    return get_company_id_by_name(company_name)


@_make_tool
def list_fvo_years_for_company_tool(company_id: int) -> List[int]:
    """List fiscal years that have FVO totals for a company.

    Args:
        company_id: The primary-key integer obtained from
            ``get_company_id_by_name_tool``.

    Returns:
        A list of fiscal years (ascending order) for which a fair-value-option
        total exists in the database.
    """

    return list_fvo_years_for_company(company_id)


@_make_tool
def get_fvo_total_tool(company_id: int, year: int) -> int:
    """Fetch the company’s aggregate gain/(loss) under the FVO for *year*.

    Args:
        company_id: The internal identifier of the company.
        year: Fiscal year whose total gain/(loss) is requested (e.g. 2018).

    Returns:
        Signed integer amount (in *millions* of USD).  A positive value
        denotes a net gain while a negative value denotes a net loss.
    """

    return get_fvo_total(company_id, year)

###############################################################################
#                          SUPPLEMENTARY / NOISE TOOLS                        #
###############################################################################


@_make_tool
def get_fvo_component_breakdown_tool(company_id: int, year: int) -> List[Tuple[str, int]]:
    """Return the component line items that constitute the yearly FVO total.

    Args:
        company_id: The company’s numeric identifier.
        year: Fiscal year for which the component breakdown is desired.

    Returns:
        A list of tuples ``(line_item, amount)`` where *amount* is expressed
        in millions of USD.  The sum of the *amount* values equals the figure
        returned by ``get_fvo_total_tool`` for the same inputs.
    """

    return get_fvo_component_breakdown(company_id, year)


@_make_tool
def list_companies_tool() -> List[str]:
    """Return the canonical names of all companies in the dataset.

    Args:
        None

    Returns:
        A list of company names sorted alphabetically.
    """

    return list_companies()


@_make_tool
def sample_misc_transaction_pnl_tool(company_id: int, n: int = 5) -> List[float]:
    """Sample random P&L values from the *misc_transactions* noise table.

    Args:
        company_id: Integer identifier of the company whose miscellaneous
            transactions we want to sample.
        n: Number of random rows to return.  Defaults to **5**.

    Returns:
        A list containing *n* floating-point P&L numbers (millions of USD).
        This tool is a distraction and **not** required to answer the core
        question.
    """

    return sample_misc_transaction_pnl(company_id, n)


# ---------------------------------------------------------------------------
# Public list of tool callables imported by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    get_company_id_by_name_tool,
    list_fvo_years_for_company_tool,
    get_fvo_total_tool,
    get_fvo_component_breakdown_tool,
    list_companies_tool,
    sample_misc_transaction_pnl_tool,
]
