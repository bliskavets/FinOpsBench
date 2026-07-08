from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the augmented finance-QA helper functions as **smolagents** tools so
that `agent_runner.py` (or any other consumer) can interact with them via the
standard tool-calling interface.

Each helper in `tools_augmented.py` is wrapped with the `@smolagents.tools.tool`
decorator and exported inside the ``TOOLS`` list expected by
`agent_runner.py`.

The wrapper doc-strings follow the Google-style convention that *smolagents*
expects – every argument present in the function signature is documented under
an ``Args:`` block and a ``Returns:`` section is provided.  This satisfies the
schema generator used by the library (see the traceback in the prompt).
"""

from pathlib import Path
from typing import Any, Dict, List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Ensure the SQLite DB exists before any tool call is attempted
# ---------------------------------------------------------------------------
DB_PATH = "synthetic_finance_augmented.db"
if not Path(DB_PATH).exists():
    # Lazily create the DB on first import so that downstream helpers work.
    import synthetic_db_generator_augmented as _db_gen

    _db_gen.main(DB_PATH)

# ---------------------------------------------------------------------------
# Import the low-level helper functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_acquisitions_by_acquirer,
    get_asset_id_in_acquisition,
    get_asset_value_thousands,
    get_asset_useful_life_years,
    compute_straight_line_amortisation,
    get_total_intangible_asset_value_for_acquisition,
    list_assets_in_category,
)

# ---------------------------------------------------------------------------
# Tool wrappers with fully-specified doc-strings
# ---------------------------------------------------------------------------


@_make_tool
def list_acquisitions_by_acquirer_tool(acquirer_name: str) -> List[Dict[str, Any]]:
    """Return acquisitions undertaken by a specific acquirer.

    Args:
        acquirer_name: Legal entity name of the acquirer (case-insensitive),
            e.g. "Adobe Inc.".

    Returns:
        A list of dictionaries.  Each dictionary contains:
            • ``acquisition_id`` – integer identifier.
            • ``target_name`` – the name of the target company.
            • ``close_date`` – close date in ISO ``YYYY-MM-DD`` format.
    """

    return list_acquisitions_by_acquirer(acquirer_name)


@_make_tool
def get_asset_id_in_acquisition_tool(acquisition_id: int, asset_name_keyword: str) -> Optional[int]:
    """Locate an intangible asset within a specific acquisition.

    Args:
        acquisition_id: Identifier obtained from
            ``list_acquisitions_by_acquirer_tool``.
        asset_name_keyword: Case-insensitive substring that must appear in the
            asset name (e.g. "trademark").

    Returns:
        The ``asset_id`` (integer) of the *first* matching asset, or ``None`` if
        no match is found.
    """

    return get_asset_id_in_acquisition(acquisition_id, asset_name_keyword)


@_make_tool
def get_asset_value_thousands_tool(asset_id: int) -> int:
    """Fetch the acquisition-date fair value of an intangible asset.

    Args:
        asset_id: Identifier returned by
            ``get_asset_id_in_acquisition_tool``.

    Returns:
        The asset's fair value expressed in *thousands* of U.S. dollars.
    """

    return get_asset_value_thousands(asset_id)


@_make_tool
def get_asset_useful_life_years_tool(asset_id: int) -> int:
    """Retrieve the useful life, in years, of an intangible asset.

    Args:
        asset_id: Identifier of the intangible asset whose useful life is
            required.

    Returns:
        Useful life measured in *years* (integer).
    """

    return get_asset_useful_life_years(asset_id)


@_make_tool
def compute_straight_line_amortisation_tool(amount_thousands: int, useful_life_years: int) -> int:
    """Compute yearly amortisation expense using the straight-line method.

    Args:
        amount_thousands: Cost basis of the asset expressed in thousands of
            U.S. dollars.
        useful_life_years: Useful life of the asset in years.

    Returns:
        Yearly amortisation expense, in thousands of U.S. dollars (integer
        division is applied).
    """

    return compute_straight_line_amortisation(amount_thousands, useful_life_years)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools (exported for completeness)
# ---------------------------------------------------------------------------


@_make_tool
def get_total_intangible_asset_value_for_acquisition_tool(acquisition_id: int) -> int:
    """Return the aggregated intangible asset value for an acquisition.

    Args:
        acquisition_id: Identifier of the acquisition of interest.

    Returns:
        Sum of intangible asset fair values (in thousands of dollars).
    """

    return get_total_intangible_asset_value_for_acquisition(acquisition_id)


@_make_tool
def list_assets_in_category_tool(category_name: str) -> List[str]:
    """List the names of assets that belong to a given category.

    Args:
        category_name: Category label such as "Technology" or "Brand".

    Returns:
        A list of asset names (strings) that fall within the specified
        category.
    """

    return list_assets_in_category(category_name)


# ---------------------------------------------------------------------------
# Public export – consumed by `agent_runner.py`
# ---------------------------------------------------------------------------
TOOLS = [
    list_acquisitions_by_acquirer_tool,
    get_asset_id_in_acquisition_tool,
    get_asset_value_thousands_tool,
    get_asset_useful_life_years_tool,
    compute_straight_line_amortisation_tool,
    # Optional extras — included to mirror the full toolkit
    get_total_intangible_asset_value_for_acquisition_tool,
    list_assets_in_category_tool,
]
