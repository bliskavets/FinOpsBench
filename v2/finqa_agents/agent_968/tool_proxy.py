from __future__ import annotations
"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions from *tools_augmented.py* as smolagents tools so
that *agent_runner.py* can import a single `TOOLS` list.

smolagents is strict about docstrings: every parameter appearing in the
function signature **must** be documented under an ``Args`` section (Google
style) otherwise JSON-schema generation fails.  The original version of this
file lacked such details and therefore blew up at import-time.  This revision
adds fully-fledged docstrings that satisfy smolagents’ parser.
"""

from typing import Dict, List, Optional, Callable, Any
import functools

# ---------------------------------------------------------------------------
# Business-logic helpers (direct DB interaction)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    list_years_for_company,
    list_cash_component_names,
    get_component_amount,
    get_credit_facility_amount,
    get_negative_cash_components,
)

# ---------------------------------------------------------------------------
# smolagents helper – converts a callable into a JSON-schema aware *tool*
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool  # type: ignore

# ---------------------------------------------------------------------------
# Public tool wrappers
# ---------------------------------------------------------------------------


@_make_tool
def list_companies_tool() -> List[str]:
    """Return an alphabetically-sorted list of all company names in the DB.

    Args:
        None

    Returns:
        A list of company names ordered alphabetically.
    """

    return list_companies()


@_make_tool
def list_years_for_company_tool(company_name: str) -> List[int]:
    """List fiscal years that contain cash-component data for a company.

    Args:
        company_name: Exact legal name of the company (e.g. "BlackRock").

    Returns:
        A list of fiscal years in ascending order.
    """

    return list_years_for_company(company_name)


@_make_tool
def list_cash_component_names_tool(company_name: str, year: int) -> List[str]:
    """List every cash component recorded for *company_name* in *year*.

    Args:
        company_name: Company for which the cash-component names are requested.
        year: Fiscal year of interest (e.g. 2017).

    Returns:
        A list of component names (strings).
    """

    return list_cash_component_names(company_name, year)


@_make_tool
def get_component_amount_tool(company_name: str, year: int, component_name: str) -> int:
    """Fetch the numeric amount (in millions USD) for a specific component.

    Args:
        company_name: Company whose component amount you wish to retrieve.
        year: Fiscal year (e.g. 2017).
        component_name: Exact component name stored in the DB (e.g.
            "cash and cash equivalents ( 1 )").

    Returns:
        The component amount expressed in millions of U.S. dollars.
    """

    return get_component_amount(company_name, year, component_name)


# ---------------------------------------------------------------------------
# Supplementary / distractor tools – exported for completeness.
# ---------------------------------------------------------------------------


@_make_tool
def get_credit_facility_amount_tool(company_name: str, year: int) -> Optional[int]:
    """Return the undrawn credit-facility amount for the specified inputs.

    Args:
        company_name: Company whose undrawn credit facility you want.
        year: Fiscal year of interest.

    Returns:
        Amount in millions of USD, or ``None`` if the component is absent.
    """

    return get_credit_facility_amount(company_name, year)


@_make_tool
def get_negative_cash_components_tool(company_name: str, year: int) -> Dict[str, int]:
    """Retrieve cash components with *negative* values for the given inputs.

    Args:
        company_name: The company of interest.
        year: Fiscal year (e.g. 2016).

    Returns:
        Mapping of component names → negative amounts (in millions of USD).
    """

    return get_negative_cash_components(company_name, year)


# ---------------------------------------------------------------------------
# Optional patch – ensure that ``ToolCallingAgent.run`` always returns a str
# in ``result.output`` because *agent_runner.py* calls ``strip()`` on it.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore[attr-defined]

    _orig_run: Callable[..., Any] = ToolCallingAgent.run  # type: ignore

    @functools.wraps(_orig_run)
    def _run_with_str_output(self, *args, **kwargs):  # type: ignore[override]
        result = _orig_run(self, *args, **kwargs)
        if not isinstance(result.output, str):
            result.output = str(result.output)
        return result

    ToolCallingAgent.run = _run_with_str_output  # type: ignore[assignment]
except Exception:  # pragma: no cover – silently ignore if smolagents missing
    pass

# ---------------------------------------------------------------------------
# Aggregate list imported by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_companies_tool,
    list_years_for_company_tool,
    list_cash_component_names_tool,
    get_component_amount_tool,
    get_credit_facility_amount_tool,
    get_negative_cash_components_tool,
]
