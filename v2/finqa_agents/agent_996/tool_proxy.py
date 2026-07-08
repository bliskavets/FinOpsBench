from __future__ import annotations

"""tool_proxy.py – exposes the DB-helper functions as *smolagents* tools.

The *agent_runner.py* script expects to import a list named ``TOOLS`` that
contains the **wrapped** versions of the helper functions from
``tools_augmented.py``.  These wrappers are produced via the
``@smolagents.tools.tool`` decorator (aliased here as ``@_make_tool``).

When the *smolagents* package is absent we fall back to a minimal stub so the
rest of the evaluation pipeline can still import and call the tools without
raising errors.
"""

from typing import List, Tuple

# ---------------------------------------------------------------------------
# 1️⃣  Robust import of the decorator – with fallback when *smolagents* is absent
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – evaluation sandbox may omit the lib

    class _StubTool:  # pylint: disable=too-few-public-methods
        """Very small substitute for ``smolagents.tools.Tool``.

        Provides the bare minimum API: *callable* plus ``name`` & ``description``
        attributes so that downstream code can treat it like a real Tool.
        """

        def __init__(self, fn):
            self.fn = fn
            self.name = fn.__name__
            self.description = fn.__doc__ or ""

        def __call__(self, *args, **kwargs):  # noqa: D401
            return self.fn(*args, **kwargs)

    def _make_tool(fn):  # type: ignore  # noqa: D401
        """Fallback decorator that turns *fn* into a stub‐tool instance."""
        return _StubTool(fn)

# ---------------------------------------------------------------------------
# 2️⃣  Import the *domain* helper functions that actually query the SQLite DB
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – imported after fallback logic
    list_facilities,
    list_categories,
    list_balance_periods_for_facility,
    get_balance_amount,
    list_movements_for_year,
    sum_category_balance_across_facilities,
    get_random_noise_record,
)

# Only for type-hints within docstrings – keeps them readable.
_StrIntList = List[Tuple[str, int]]

# ---------------------------------------------------------------------------
# 3️⃣  Wrap helpers so *smolagents* can introspect & invoke them
# ---------------------------------------------------------------------------


@_make_tool
def list_facilities_tool() -> List[str]:
    """Return the names of every facility present in the database.

    Returns:
        A list of facility names (e.g., ``["Avondale", "Newport News", ...]``).
    """

    return list_facilities()


@_make_tool
def list_categories_tool() -> List[str]:
    """Return every accounting category available in the database.

    Returns:
        A list of category names.
    """

    return list_categories()


@_make_tool
def list_balance_periods_for_facility_tool(
    facility_name: str, 
    category_name: str
) -> List[str]:
    """List *balance* period labels for the specified facility & category.

    Args:
        facility_name: Exact facility name (e.g., ``"Avondale"``).
        category_name: Exact category name (e.g., ``"employee compensation"``).
    Returns:
        A list of balance-period labels such as
        ``["balance at december 31 2010", "balance at december 31 2011", ...]``.
    """

    return list_balance_periods_for_facility(facility_name, category_name)


@_make_tool
def get_balance_amount_tool(
    facility_name: str, 
    category_name: str, 
    period_label: str
) -> int:
    """Fetch the numeric *balance* amount for the given keys.

    Args:
        facility_name: Facility name (e.g., ``"Avondale"``).
        category_name: Category name (e.g., ``"employee compensation"``).
        period_label: Exact balance period label (e.g., ``"balance at december 31 2011"``).
    Returns:
        Signed integer amount (in millions of USD).
    """

    return get_balance_amount(facility_name, category_name, period_label)


@_make_tool
def list_movements_for_year_tool(
    facility_name: str, 
    category_name: str, 
    year: int
) -> _StrIntList:
    """Return all *movement* entries (payments, adjustments, etc.) for a year.

    Args:
        facility_name: Facility name.
        category_name: Category name.
        year: Fiscal year of interest (e.g., ``2011``).
    Returns:
        A list of tuples ``(period_label, amount)``.
    """

    return list_movements_for_year(facility_name, category_name, year)


# ----------------------------- Distractor tools ----------------------------


@_make_tool
def sum_category_balance_across_facilities_tool(
    period_label: str, 
    category_name: str
) -> int:
    """Sum a category’s balance **across all facilities** for a given period.

    Args:
        period_label: Balance-period label to query (e.g., ``"balance at december 31 2011"``).
        category_name: Category whose balance will be summed (e.g., ``"employee compensation"``).
    Returns:
        The aggregated signed integer amount (in millions of USD) across every
        facility present in the database.
    """

    return sum_category_balance_across_facilities(period_label, category_name)


@_make_tool
def get_random_noise_record_tool() -> Tuple[str, str, str, int]:
    """Return a random (facility, category, period, amount) record.

    This is purely for distraction and is *not* required for the primary task.

    Returns:
        A tuple ``(facility_name, category_name, period_label, amount)``.
    """

    return get_random_noise_record()

# ---------------------------------------------------------------------------
# 4️⃣  Aggregate into the list that *agent_runner.py* imports
# ---------------------------------------------------------------------------

TOOLS = [
    list_facilities_tool,
    list_categories_tool,
    list_balance_periods_for_facility_tool,
    get_balance_amount_tool,
    list_movements_for_year_tool,
    sum_category_balance_across_facilities_tool,
    get_random_noise_record_tool,
]
