"""tool_proxy.py – Expose the *augmented* finance-database helpers as
smolagents-compatible tools so that `agent_runner.py` can import and use them.

Each wrapper is a very thin layer: it just forwards the call to the real
implementation in `tools_augmented.py` but adds the @_make_tool decorator so
that *smolagents* recognises it as an invokable tool.
"""

from __future__ import annotations

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying domain helpers (the "real" logic lives here)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_instruments,
    get_maturity_amount_for_instrument,
    get_total_debt_maturities,
    list_year_buckets_for_instrument,
    get_total_distractor_debt,
)

###############################################################################
# TOOL WRAPPERS – minimal glue around the helpers above
###############################################################################


@_make_tool
def list_all_instruments_tool() -> List[Tuple[int, str, str]]:  # noqa: D401
    """Return the complete roster of financing instruments.

    Returns:
        A list of tuples ``(id, name, type)`` ordered by *id*.
    """

    return list_all_instruments()


@_make_tool
def get_maturity_amount_for_instrument_tool(instrument_id: int, year_bucket: str) -> int:  # noqa: E501,D401
    """Return principal (in *thousands USD*) maturing for a specific bucket.

    Args:
        instrument_id: Numeric *id* of the instrument as given by
            ``list_all_instruments_tool``.
        year_bucket: Year label (e.g. "2009" or "thereafter").
    Returns:
        Amount in thousands of US dollars (``0`` if none).
    """

    return get_maturity_amount_for_instrument(instrument_id, year_bucket)


@_make_tool
def get_total_debt_maturities_tool() -> int:  # noqa: D401
    """Return the disclosed *grand total* of all scheduled debt maturities.

    Returns:
        Total principal, in thousands of US dollars, as stored in the DB.
    """

    return get_total_debt_maturities()


@_make_tool
def list_year_buckets_for_instrument_tool(instrument_id: int) -> List[str]:  # noqa: D401,E501
    """List all maturity buckets in which the instrument has any balance.

    Args:
        instrument_id: Numeric *id* as per ``list_all_instruments_tool``.
    Returns:
        An ordered list of bucket labels (e.g. ["2007", "2010", "thereafter"]).
    """

    return list_year_buckets_for_instrument(instrument_id)


@_make_tool
def get_total_distractor_debt_tool() -> int:  # noqa: D401
    """Return an immaterial debt metric *not required* for the main task.

    Exists solely to enlarge the agent's action space.

    Returns:
        Arbitrary integer value (thousands USD).
    """

    return get_total_distractor_debt()


# ---------------------------------------------------------------------------
# Public export consumed by `agent_runner.py`
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_instruments_tool,
    get_maturity_amount_for_instrument_tool,
    get_total_debt_maturities_tool,
    list_year_buckets_for_instrument_tool,
    get_total_distractor_debt_tool,
]
