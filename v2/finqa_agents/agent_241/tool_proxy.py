from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions contained in *tools_augmented.py*
as **smolagents** tool objects so that *agent_runner.py* can construct a
`ToolCallingAgent` that is able to query the synthetic SQLite database and
perform the required calculations.

The wrapper layer takes care of lazily creating the database the first time
any of the tools are invoked.  This makes the toolkit self-contained: running
`agent_runner.py` in a fresh environment (where *synthetic_finance.db* does
not yet exist) will transparently build the DB before the first query.
"""

from pathlib import Path
from typing import Any, Dict, List

# ---------------------------------------------------------------------------
# 1.  Lazy database bootstrap
# ---------------------------------------------------------------------------
_DB_READY: bool = False


def _ensure_database() -> None:  # noqa: D401 – simple helper, not public API
    """Create *synthetic_finance.db* **once** per interpreter session if missing.

    The generator script is imported only when needed so we avoid an
    unconditional import (which would be wasteful if the DB is already
    present).
    """

    global _DB_READY
    if _DB_READY:
        return

    db_path = Path("synthetic_finance.db")
    if not db_path.exists():
        import synthetic_db_generator_augmented as _dbgen  # local import

        _dbgen.main()
    _DB_READY = True


# ---------------------------------------------------------------------------
# 2.  Import the underlying business-logic helpers
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – imported after DB helper
    get_region_id,
    get_commodity_id,
    get_volume,
    calculate_percentage,
    list_all_regions,
    get_region_metadata,
)

# ---------------------------------------------------------------------------
# 3.  Wrap each helper with @tool so that smolagents can call it
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool  # type: ignore


@_make_tool
def get_region_id_tool(region_name: str) -> int:  # noqa: D401 – verb form fine
    """Return the *internal identifier* for a geographic region.

    Args:
        region_name: Human-readable region label, e.g. ``"u.s. onshore"``.

    Returns:
        The integer primary-key associated with the region in the database.
    """

    _ensure_database()
    return get_region_id(region_name)


@_make_tool
def get_commodity_id_tool(commodity_name: str) -> int:
    """Return the *internal identifier* for a commodity such as ``"gas"``.

    Args:
        commodity_name: Commodity label (case-insensitive), e.g. ``"oil"`` or
            ``"ngls"``.

    Returns:
        The integer primary-key associated with the commodity in the database.
    """

    _ensure_database()
    return get_commodity_id(commodity_name)


@_make_tool
def get_volume_tool(region_id: int, commodity_id: int, fiscal_year: int) -> float:
    """Fetch the production *volume* for a (region, commodity, year) tuple.

    Args:
        region_id: Region identifier obtained via :pyfunc:`get_region_id_tool`.
        commodity_id: Commodity identifier obtained via
            :pyfunc:`get_commodity_id_tool`.
        fiscal_year: Reporting year (e.g., ``2011``).

    Returns:
        The production volume expressed in the unit tied to the commodity
        (for gas the unit is *Bcf*).
    """

    _ensure_database()
    return get_volume(region_id, commodity_id, fiscal_year)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 2) -> str:
    """Compute ``part / whole × 100`` and format as a percentage string.

    Args:
        part: Numerator in the percentage calculation.
        whole: Denominator in the percentage calculation (must be non-zero).
        decimals: Number of decimal places in the resulting string.  Defaults
            to ``2``.

    Returns:
        A string such as ``"78.72%"``.
    """

    return calculate_percentage(part, whole, decimals=decimals)


@_make_tool
def list_all_regions_tool(onshore_only: bool = False) -> List[str]:
    """Return the list of region names contained in the database.

    Args:
        onshore_only: If ``True``, limit the result to *on-shore* regions only.
            Defaults to ``False`` (returns all regions).

    Returns:
        A list of region name strings.
    """

    _ensure_database()
    return list_all_regions(onshore_only=onshore_only)


@_make_tool
def get_region_metadata_tool(region_name: str) -> Dict[str, str]:
    """Return metadata for a given region.

    Args:
        region_name: Human-readable region label (case-insensitive).

    Returns:
        A dictionary with keys ``"country"`` and ``"onshore_offshore"``.
    """

    _ensure_database()
    return get_region_metadata(region_name)


# ---------------------------------------------------------------------------
# 4.  Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS: List[Any] = [
    get_region_id_tool,
    get_commodity_id_tool,
    get_volume_tool,
    calculate_percentage_tool,
    list_all_regions_tool,
    get_region_metadata_tool,
]
