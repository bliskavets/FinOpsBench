from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the finance-domain helper functions as *smolagents*-compatible tools.
Each helper is wrapped with the `@tool` decorator so that the library can
build a JSON schema describing its signature.  All required arguments are
explicitly documented inside the docstring – *smolagents* parses these
sections to validate the schema, therefore every parameter **must** be
mentioned.

The exported list `TOOLS` is what `agent_runner.py` imports and feeds to the
`ToolCallingAgent`.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
#  Underlying domain helpers from `tools_augmented.py`
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id_by_name,
    list_event_ids,
    get_issuance_shares,
    aggregate_shares,
    get_dividend_event_ids,  # distractor
    get_repurchase_amounts,  # distractor
)

###############################################################################
#                           Core, useful tools                               #
###############################################################################


@_make_tool
def get_company_id_by_name_tool(company_name: str) -> Optional[int]:
    """Return the internal numeric id of *company_name*.

    Args:
        company_name: Exact legal name of the company (case-insensitive),
            e.g. "Kraft Heinz".

    Returns:
        The primary-key id of the company if it exists, otherwise ``None``.
    """
    return get_company_id_by_name(company_name)


@_make_tool
def list_event_ids_tool(
    company_id: int,
    category: str,
    start_date: str,
    end_date: str,
) -> List[int]:
    """List event ids matching the supplied filters.

    Args:
        company_id: Numeric id previously obtained by
            ``get_company_id_by_name_tool``.
        category: Human-readable category label such as ``"issuance"`` or
            ``"repurchase"``.
        start_date: Inclusive lower boundary in ISO format ``YYYY-MM-DD``.
        end_date: Inclusive upper boundary in ISO format ``YYYY-MM-DD``.

    Returns:
        A list of integer ids for events that satisfy the constraints.
    """
    return list_event_ids(
        company_id=company_id,
        category=category,
        start_date=start_date,
        end_date=end_date,
    )


@_make_tool
def get_issuance_shares_tool(event_ids: List[int]) -> List[int]:
    """Translate issuance-event ids into their respective share counts.

    Args:
        event_ids: List of event ids that correspond to *issuance* events.

    Returns:
        A list containing the integer ``shares`` value for each event id.
        If *event_ids* is empty, an empty list is returned.
    """
    return get_issuance_shares(event_ids)


@_make_tool
def aggregate_shares_tool(numbers: List[int]) -> int:
    """Sum a list of integers and return the total.

    Args:
        numbers: Iterable of integers – for example share counts that need to
            be aggregated.

    Returns:
        The arithmetic sum of the provided numbers.  Returns ``0`` if the list
        is empty.
    """
    return aggregate_shares(numbers)

###############################################################################
#                        Distractor / noise tools                            #
###############################################################################


@_make_tool
def get_dividend_event_ids_tool(company_name: str, year: int) -> List[int]:
    """Return ids of *dividend* events for *company_name* within *year*.

    Args:
        company_name: Exact name of the company.
        year: Calendar year of interest (e.g. ``2015``).

    Returns:
        A list of integer event ids corresponding to dividend events.  Often
        empty – this tool exists mainly as a distractor.
    """
    return get_dividend_event_ids(company_name, year)


@_make_tool
def get_repurchase_amounts_tool(company_name: str, year: int) -> List[int]:
    """Return share amounts tied to *repurchase* events (if any).

    Args:
        company_name: Exact name of the company.
        year: Calendar year of interest.

    Returns:
        A list of integers representing share counts associated with share
        repurchases.  Frequently returns an empty list; included as noise.
    """
    return get_repurchase_amounts(company_name, year)

###############################################################################
#                           Public registry                                  #
###############################################################################

TOOLS = [
    get_company_id_by_name_tool,
    list_event_ids_tool,
    get_issuance_shares_tool,
    aggregate_shares_tool,
    get_dividend_event_ids_tool,   # distractor
    get_repurchase_amounts_tool,   # distractor
]
