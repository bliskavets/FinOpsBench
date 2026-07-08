from __future__ import annotations

"""tool_proxy.py
------------------
Light-weight proxy that exposes the *domain* helpers contained in
`tools_augmented.py` as smolagents-compatible tools.  The wrappers do **no**
extra work – they merely forward the call and add a rich docstring so the
language-model agent understands every tool’s purpose.

This file is deliberately kept independent from `agent.py`; it can therefore
be imported by any runner (e.g. `agent_runner.py`) that simply needs a `TOOLS`
registry.
"""

from typing import Any, Dict, List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying business-logic functions                                         
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_category_id,
    list_all_categories,
    get_rollforward_amount_by_id,
    get_ending_unrecognized_tax_benefit,
    get_average_fx_rate,
    get_tax_audit_status,
)

###############################################################################
#  Wrapper functions – each decorated so *smolagents* can discover them.      #
###############################################################################


@_make_tool
def get_category_id_tool(category_name: str) -> int:  # noqa: D401 – simple wrapper
    """Return the *numeric* id corresponding to a roll-forward category.

    Args:
        category_name: Exact textual name of the category (e.g. "settlements").
    Returns:
        Integer primary-key id.
    """
    return get_category_id(category_name)


@_make_tool
def list_all_categories_tool() -> List[Dict[str, Any]]:
    """List every roll-forward category available in the database.

    Returns:
        List of dicts with keys ``id``, ``name`` and ``description``.
    """
    return list_all_categories()


@_make_tool
def get_rollforward_amount_by_id_tool(year: int, category_id: int) -> float:
    """Fetch the amount (in millions) for a given ``year`` and ``category_id``.

    Args:
        year: Fiscal year (e.g. 2015).
        category_id: Primary-key id obtained via ``get_category_id_tool``.
    Returns:
        Recorded amount in millions.
    """
    return get_rollforward_amount_by_id(year, category_id)


@_make_tool
def get_ending_unrecognized_tax_benefit_tool(year: int) -> float:
    """Return the *ending* balance of unrecognised tax benefits for ``year``.

    Args:
        year: Fiscal year of interest.
    Returns:
        Ending balance (in millions).
    """
    return get_ending_unrecognized_tax_benefit(year)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools                                           
# ---------------------------------------------------------------------------


@_make_tool
def get_average_fx_rate_tool(currency: str, year: int) -> float:
    """Return the average USD exchange rate for ``currency`` during ``year``.

    Args:
        currency: ISO currency code (e.g. "EUR").
        year: Calendar year (e.g. 2016).
    Returns:
        Average USD/FX rate.
    """
    return get_average_fx_rate(currency, year)


@_make_tool
def get_tax_audit_status_tool(jurisdiction: str, tax_year: int) -> str:
    """Return the tax-audit status for a jurisdiction and tax year.

    Args:
        jurisdiction: Country / jurisdiction name (e.g. "Brazil").
        tax_year: Tax year under examination.
    Returns:
        Short text describing the audit status ("open", "closed", etc.).
    """
    return get_tax_audit_status(jurisdiction, tax_year)


###############################################################################
# TOOL registry expected by *agent_runner.py*                                 
###############################################################################

TOOLS = [
    get_category_id_tool,
    list_all_categories_tool,
    get_rollforward_amount_by_id_tool,
    get_ending_unrecognized_tax_benefit_tool,
    # Distraction helpers below (not required for the optimal answer)
    get_average_fx_rate_tool,
    get_tax_audit_status_tool,
]
