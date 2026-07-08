from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin *adapter* layer that re-exports the finance-domain helper
functions defined in ``tools_augmented.py`` as **smolagents** tools so
that they can be consumed by ``agent_runner.py``.

Each wrapper is decorated with ``@_make_tool`` which lets *smolagents*
extract the function signature and a JSON schema from the docstring.
The docstrings therefore MUST contain an ``Args:`` block with an entry
for **every** parameter – otherwise the library raises
``DocstringParsingException`` (which is what happened before this fix).
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying business-logic implementations                                  
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_company_names,
    get_company_id_by_name,
    list_aro_balance_labels_for_company,
    get_aro_balance_for_company_by_label,
    list_snapshot_dates_for_company,
    get_snapshot_component_amount,
)

# ---------------------------------------------------------------------------
# Wrapper functions exposed to the LLM                                        
# ---------------------------------------------------------------------------


@_make_tool
def list_all_company_names_tool() -> List[str]:
    """Return *all* company names stored in the synthetic finance database.

    Returns:
        A lexicographically-sorted list of company names.
    """

    return list_all_company_names()


@_make_tool
def get_company_id_by_name_tool(company_name: str) -> Optional[int]:
    """Resolve the numeric ``company_id`` for a given company.

    Args:
        company_name: Exact (case-insensitive) company name as it appears in
            the database.

    Returns:
        The integer ``company_id`` if the company exists, otherwise ``None``.
    """

    return get_company_id_by_name(company_name)


@_make_tool
def list_aro_balance_labels_for_company_tool(company_id: int) -> List[str]:
    """List every ARO balance *label* recorded for a company.

    Args:
        company_id: Numeric identifier of the company whose labels should be
            returned.  Obtain this via ``get_company_id_by_name_tool``.

    Returns:
        Chronologically-ordered list of free-text labels describing each ARO
        snapshot for the company.
    """

    return list_aro_balance_labels_for_company(company_id)


@_make_tool
def get_aro_balance_for_company_by_label_tool(company_id: int, label: str) -> Optional[int]:
    """Retrieve the ARO balance (in millions) for *company_id* at *label*.

    Args:
        company_id: Numeric identifier of the company.
        label: Exact ARO balance label obtained from
            ``list_aro_balance_labels_for_company_tool``.

    Returns:
        The balance in millions if present, otherwise ``None``.
    """

    return get_aro_balance_for_company_by_label(company_id, label)


@_make_tool
def list_snapshot_dates_for_company_tool(company_id: int, start_date: str, end_date: str) -> List[str]:
    """Return snapshot *dates* for a company within a given range.

    Args:
        company_id: Numeric identifier of the company.
        start_date: Inclusive lower-bound date in ISO format (``YYYY-MM-DD``).
        end_date: Inclusive upper-bound date in ISO format (``YYYY-MM-DD``).

    Returns:
        List of snapshot dates (``YYYY-MM-DD``) sorted chronologically.
    """

    return list_snapshot_dates_for_company(company_id, start_date, end_date)


@_make_tool
def get_snapshot_component_amount_tool(snapshot_id: int, component_type: str) -> Optional[int]:
    """Return the amount for a given component of an ARO snapshot.

    Args:
        snapshot_id: Primary-key of the snapshot in question.
        component_type: Component type – one of ``opening``, ``additions``,
            ``accretion``, ``payments`` or ``closing`` (case-insensitive).

    Returns:
        The amount (in millions) for the requested component if it exists,
        otherwise ``None``.
    """

    return get_snapshot_component_amount(snapshot_id, component_type)


# ---------------------------------------------------------------------------
# Public export consumed by agent_runner.py                                   
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_company_names_tool,
    get_company_id_by_name_tool,
    list_aro_balance_labels_for_company_tool,
    get_aro_balance_for_company_by_label_tool,
    list_snapshot_dates_for_company_tool,
    get_snapshot_component_amount_tool,
]
