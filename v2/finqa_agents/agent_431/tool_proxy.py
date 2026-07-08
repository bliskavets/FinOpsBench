from __future__ import annotations

# ---------------------------------------------------------------------------
#  Tool proxy that exposes the augmented finance tools to *smolagents*
# ---------------------------------------------------------------------------
from typing import List, Optional

from smolagents.tools import tool as _make_tool  # type: ignore – will exist in eval env

from tools_augmented import (
    get_company_id_by_name,
    list_all_company_names,
    get_current_obligation_period,
    list_all_period_labels,
    get_lease_type_id_by_name,
    list_available_lease_types,
    get_lease_obligation,
    get_total_lease_obligation,
    get_average_operating_lease_obligation,
    get_capital_lease_obligation,
)

###############################################################################
#                            Thin wrapper functions                           #
#                                                                             #
#  These wrappers do *not* change behaviour; they merely add the @_make_tool  #
#  decorator so that HuggingFace's *smolagents* library can discover them and  #
#  auto-generate the JSON-schema needed for tool calling.                      #
###############################################################################

@_make_tool
def get_company_id_by_name_tool(company_name: str) -> Optional[int]:
    """Return the internal numeric identifier for a company.

    Args:
        company_name (str): Exact company name (e.g., "Marathon Oil Corporation").

    Returns:
        Optional[int]: Primary-key ID of the company or ``None`` if not present.
    """
    return get_company_id_by_name(company_name)


@_make_tool
def list_all_company_names_tool() -> List[str]:
    """List every company stored in the database.

    Args:
        None

    Returns:
        List[str]: Alphabetically sorted company names.
    """
    return list_all_company_names()


@_make_tool
def get_current_obligation_period_tool(company_id: int) -> Optional[str]:
    """Return the period label representing obligations that are currently due.

    Args:
        company_id (int): Numeric ID obtained from *get_company_id_by_name_tool*.

    Returns:
        Optional[str]: Period label such as "2010" or ``None`` if undefined.
    """
    return get_current_obligation_period(company_id)


@_make_tool
def list_all_period_labels_tool() -> List[str]:
    """Return every period label defined in the system.

    Args:
        None

    Returns:
        List[str]: Period labels (e.g., ["2010", "2011", …, "total"]).
    """
    return list_all_period_labels()


@_make_tool
def get_lease_type_id_by_name_tool(lease_type_name: str) -> Optional[int]:
    """Translate a lease-type name into its internal identifier.

    Args:
        lease_type_name (str): Either "operating" or "capital".

    Returns:
        Optional[int]: Lease-type ID or ``None`` if the name is invalid.
    """
    return get_lease_type_id_by_name(lease_type_name)


@_make_tool
def list_available_lease_types_tool() -> List[str]:
    """List the names of all lease types contained in the database.

    Args:
        None

    Returns:
        List[str]: Lease type names (e.g., ["capital", "operating"]).
    """
    return list_available_lease_types()


@_make_tool
def get_lease_obligation_tool(company_id: int, lease_type: str, period: str) -> Optional[float]:
    """Retrieve a single lease-obligation amount.

    Args:
        company_id (int): Internal company identifier.
        lease_type (str): Lease type name ("operating" or "capital").
        period (str): Period label (e.g., "2010", "total").

    Returns:
        Optional[float]: Lease obligation in millions USD or ``None`` if missing.
    """
    return get_lease_obligation(company_id, lease_type, period)


@_make_tool
def get_total_lease_obligation_tool(company_id: int, lease_type: str) -> Optional[float]:
    """Return the *total* lease obligation for a company and lease type.

    Args:
        company_id (int): Internal company identifier.
        lease_type (str): "operating" or "capital".

    Returns:
        Optional[float]: Total obligation (in millions USD) or ``None``.
    """
    return get_total_lease_obligation(company_id, lease_type)


# ------------------------------ Distraction tools ---------------------------

@_make_tool
def get_average_operating_lease_obligation_tool(company_id: int) -> Optional[float]:
    """Return the average operating-lease obligation across non-total periods.

    Args:
        company_id (int): Internal company identifier.

    Returns:
        Optional[float]: Average obligation (in millions USD) or ``None``.
    """
    return get_average_operating_lease_obligation(company_id)


@_make_tool
def get_capital_lease_obligation_tool(company_id: int, period: str) -> Optional[float]:
    """Retrieve the *capital* lease obligation for a specific period.

    Args:
        company_id (int): Internal company identifier.
        period (str): Period label (e.g., "2014").

    Returns:
        Optional[float]: Capital lease obligation (in millions USD) or ``None``.
    """
    return get_capital_lease_obligation(company_id, period)


###############################################################################
#  The list imported by `agent_runner.py`.                                    #
###############################################################################

TOOLS = [
    get_company_id_by_name_tool,
    list_all_company_names_tool,
    get_current_obligation_period_tool,
    list_all_period_labels_tool,
    get_lease_type_id_by_name_tool,
    list_available_lease_types_tool,
    get_lease_obligation_tool,
    get_total_lease_obligation_tool,
    get_average_operating_lease_obligation_tool,
    get_capital_lease_obligation_tool,
]
