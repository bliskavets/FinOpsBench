from __future__ import annotations

"""tool_proxy.py – exposes the high-level helper functions from
*tools_augmented.py* as *smolagents* tools that the LLM can invoke.

The agent-runner simply does:

    from tool_proxy import TOOLS

and passes this list straight to `smolagents.ToolCallingAgent`.  Therefore the
module’s responsibilities are:

1. Wrap every helper that is mentioned in the system-prompt using the
   `@smolagents.tools.tool` decorator so that the agent can call it via the
   structured *tool* interface.
2. Ensure that the synthetic SQLite database exists (it is cheap to create and
   the generator is idempotent) so that the tools work even when nobody has
   run the DB-generator beforehand.
3. Export the decorated tool objects in the list `TOOLS` **in the same order**
   as they appear in the system prompt.
"""

from pathlib import Path
from typing import Dict, List

# ---------------------------------------------------------------------------
# Decorator – fall back to a no-op stub when *smolagents* is not available so
# that local linting / unit-tests can import this module without the package.
# ---------------------------------------------------------------------------
try:  # pragma: no cover – real evaluation environment provides smolagents
    from smolagents.tools import tool as _make_tool  # type: ignore
except ModuleNotFoundError:  # local/offline execution

    def _make_tool(fn):  # type: ignore  # noqa: D401 – simple passthrough
        """Stub that returns *fn* unchanged when smolagents is absent."""

        return fn

# ---------------------------------------------------------------------------
# Business logic lives in *tools_augmented.py*.  We only proxy the functions.
# ---------------------------------------------------------------------------
import tools_augmented as _t  # noqa: E402 – import after decorator shim

# ---------------------------------------------------------------------------
# Ensure the synthetic database exists so that all tools work out of the box.
# ---------------------------------------------------------------------------
_DB_PATH = Path(_t.DB_PATH)
if not _DB_PATH.exists():
    try:
        import synthetic_db_generator_augmented as _dbgen  # noqa: WPS433 – runtime import

        _dbgen.create_db(str(_DB_PATH))
    except Exception:  # pragma: no cover – any error will surface on real use
        pass

# ==========================================================================
# Wrappers – names **exactly** match those advertised in the system prompt.
# Each docstring follows the smolagents JSON-schema style.
# ==========================================================================


@_make_tool
def list_company_names() -> List[str]:
    """Return the list of all company names present in the dataset.

    Args:
        None
    Returns:
        A list of company names sorted alphabetically.
    """

    return _t.list_company_names()


@_make_tool
def get_company_id_by_name(company_name: str) -> int:
    """Return the internal numeric identifier for *company_name*.

    Args:
        company_name: Exact (case-sensitive) company name.
    Returns:
        Integer identifier used as a foreign key in the database.
    """

    return _t.get_company_id_by_name(company_name)


@_make_tool
def list_fiscal_years_for_company(company_id: int) -> List[int]:
    """List all fiscal years recorded for *company_id*.

    Args:
        company_id: Identifier obtained from `get_company_id_by_name`.
    Returns:
        A list of fiscal-year numbers in ascending order (e.g. `[2010, 2011]`).
    """

    return _t.list_fiscal_years_for_company(company_id)


@_make_tool
def get_tax_benefit_components(company_id: int, year: int) -> Dict[str, float]:
    """Return a mapping `{component_type → amount_million}` for the given year.

    Args:
        company_id: Internal company identifier.
        year: Fiscal year (e.g., `2012`).
    Returns:
        A dictionary mapping component types to amounts in millions USD.
    """

    return _t.get_tax_benefit_components(company_id, year)


@_make_tool
def get_component_amount(company_id: int, year: int, component_type: str) -> float:
    """Return the amount (in millions) for a single component.

    Args:
        company_id: Internal company identifier.
        year: Fiscal year (e.g., `2012`).
        component_type: Component string such as `'balance_end'`.
    Returns:
        Monetary amount expressed in millions of USD.
    """

    return _t.get_component_amount(company_id, year, component_type)


@_make_tool
def calculate_difference(new_value: float, old_value: float) -> float:
    """Return `new_value − old_value` rounded to one decimal place.

    Args:
        new_value: Later figure (millions USD).
        old_value: Earlier figure (millions USD).
    Returns:
        The difference rounded to one decimal place.
    """

    return _t.calculate_difference(new_value, old_value)


# ---------------------------------------------------------------------------
# Additional (distractor) tools – included because they appear in the prompt.
# ---------------------------------------------------------------------------


@_make_tool
def get_total_positive_movements(company_id: int, year: int) -> float:
    """Sum of *positive* tax-benefit component amounts for the given year.

    Args:
        company_id: Internal company identifier.
        year: Fiscal year.
    Returns:
        Total of positive component amounts (millions USD).
    """

    return _t.get_total_positive_movements(company_id, year)


@_make_tool
def compare_year_end_balances(company1: str, company2: str, year: int) -> str:
    """Compare year-end balances between two companies.

    Args:
        company1: Name of the first company.
        company2: Name of the second company.
        year: Fiscal year to compare.
    Returns:
        Human-readable sentence stating which company holds the larger balance.
    """

    return _t.compare_year_end_balances(company1, company2, year)

# ---------------------------------------------------------------------------
# Public export – order matches the listing in the system prompt.
# ---------------------------------------------------------------------------

TOOLS = [
    list_company_names,
    get_company_id_by_name,
    list_fiscal_years_for_company,
    get_tax_benefit_components,
    get_component_amount,
    calculate_difference,
    get_total_positive_movements,
    compare_year_end_balances,
]

__all__ = ["TOOLS"]