from __future__ import annotations

"""tool_proxy.py
This proxy exposes the *exact* same callable surface as tools_augmented.py but
in the form expected by HuggingFace's *smolagents* library.

Each helper from tools_augmented is wrapped with the `@_make_tool` decorator so
that smolagents can automatically derive the JSON schemas required for
function-calling chat models.  The wrappers themselves contain no business
logic – they merely forward the parameters to the underlying implementation.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw helper functions that actually talk to the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_lessee_id,
    list_units_for_lessee,
    get_contract_id,
    get_minimum_lease_payment,
    get_interest_component,  # distraction tool – not essential for answer
)

###############################################################################
# Tool wrappers – MUST have full Google-style docstrings for schema generation
###############################################################################


@_make_tool
def get_lessee_id_tool(lessee_name: str) -> int:  # noqa: D401
    """Return the primary-key identifier of a lessee.

    Args:
        lessee_name: Exact name of the lessee, e.g. "Entergy Louisiana".

    Returns:
        Integer *id* of the lessee inside the synthetic_finance.db database.
    """

    return get_lessee_id(lessee_name)


@_make_tool
def list_units_for_lessee_tool(lessee_name: str) -> List[str]:  # noqa: D401
    """List the generating-unit names that belong to a particular lessee.

    Args:
        lessee_name: Exact name of the lessee.

    Returns:
        A list of unit names (strings) associated with the lessee.
    """

    return list_units_for_lessee(lessee_name)


@_make_tool
def get_contract_id_tool(lessee_name: str, unit_name: str) -> int:  # noqa: D401
    """Return the lease-contract identifier for a (lessee, unit) pair.

    Args:
        lessee_name: Exact lessee name, e.g. "Entergy Louisiana".
        unit_name:   Exact generating-unit name, e.g. "Waterford 3".

    Returns:
        Integer *id* of the lease contract connecting the lessee and unit.
    """

    return get_contract_id(lessee_name, unit_name)


@_make_tool
def get_minimum_lease_payment_tool(contract_id: int, payment_year: str) -> int:  # noqa: D401
    """Return the *minimum lease payment* for a given contract & schedule bucket.

    Args:
        contract_id: Primary-key ID of the lease contract.
        payment_year: Schedule bucket to query (e.g. "2004", "total").

    Returns:
        Minimum lease payment amount expressed in *thousands* of USD.
    """

    return get_minimum_lease_payment(contract_id, payment_year)


# ---------------------------------------------------------------------------
# Distractor / supplementary tool – not needed for the optimal reasoning path
# ---------------------------------------------------------------------------


@_make_tool
def get_interest_component_tool(contract_id: int, payment_year: str) -> int:  # noqa: D401
    """Return the *interest* component related to a lease obligation (decoy).

    Args:
        contract_id: Primary-key ID of the lease contract.
        payment_year: Schedule bucket to query (e.g. "2004", "total").

    Returns:
        Interest component amount expressed in *thousands* of USD.
    """

    return get_interest_component(contract_id, payment_year)


# ---------------------------------------------------------------------------
# Public export consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    get_lessee_id_tool,
    list_units_for_lessee_tool,
    get_contract_id_tool,
    get_minimum_lease_payment_tool,
    get_interest_component_tool,
]