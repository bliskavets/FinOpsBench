from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions from *tools_augmented.py* as **smolagents** tools
so that `agent_runner.py` can build a `ToolCallingAgent` that understands how
to query the underlying SQLite database – but *only* through these sanctioned
APIs.

Every wrapper must have a *fully-specified* docstring (arguments **and**
return-value) because ``smolagents`` converts the docstring into an OpenAI
function-calling JSON schema at import time.  Missing descriptions will raise
``DocstringParsingException`` – exactly what happened in the previous
attempt.
"""

from typing import List, Optional, Tuple

from tools_augmented import (
    get_risk_id,
    list_all_risk_names,
    get_year_id,
    list_available_years,
    get_impact_type_id,
    get_impact_amount,
    list_top_positive_impacts,
)

# ---------------------------------------------------------------------------
# Import the official decorator.  When running static analysis *without*
# smolagents installed we fall back to a no-op decorator so that the file can
# still be imported.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – makes mypy & pylint happy in CI

    def _make_tool(func):  # type: ignore
        """Fallback replacement that leaves the wrapped callable untouched."""

        return func

###############################################################################
# Tool wrappers – **all** parameters & return values fully documented
###############################################################################


@_make_tool
def get_risk_id_tool(risk_name: str) -> Optional[int]:
    """Return the surrogate key for a *risk* category.

    Args:
        risk_name: Exact textual label of the risk category as stored in the
            database – for example "foreign exchange rates".

    Returns:
        The integer identifier used internally by the database, or ``None`` if
        the supplied name does not exist.
    """

    return get_risk_id(risk_name)


@_make_tool
def list_all_risk_names_tool() -> List[str]:
    """List every risk category available in the database.

    Returns:
        A list of strings sorted alphabetically.  Some entries are deliberate
        *decoys* and are not required for solving the evaluation task.
    """

    return list_all_risk_names()


@_make_tool
def get_year_id_tool(year: int) -> Optional[int]:
    """Translate a calendar year into its surrogate key.

    Args:
        year: Four-digit calendar year (e.g. ``2015``).

    Returns:
        Database identifier for the year, or ``None`` if that year is absent.
    """

    return get_year_id(year)


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return all years for which at least one impact record exists.

    Returns:
        A list of four-digit years in ascending order.
    """

    return list_available_years()


@_make_tool
def get_impact_type_id_tool(label: str) -> Optional[int]:
    """Convert an impact-type label into its surrogate key.

    Args:
        label: Either ``"adverse"`` or ``"positive"`` (case-sensitive).

    Returns:
        Integer identifier for the requested impact type, or ``None`` if the
        label is not recognised.
    """

    return get_impact_type_id(label)


@_make_tool
def get_impact_amount_tool(
    risk_id: int,
    year_id: int,
    impact_type_id: int,
) -> Optional[int]:
    """Retrieve the *signed* amount (millions USD) for a given fact record.

    Args:
        risk_id: Surrogate key of the risk category (see ``get_risk_id_tool``).
        year_id: Surrogate key of the calendar year (see ``get_year_id_tool``).
        impact_type_id: Surrogate key of the impact type (see
            ``get_impact_type_id_tool``).

    Returns:
        The signed integer amount (negative for adverse, positive for
        beneficial impacts) expressed in **millions of U.S. dollars**, or
        ``None`` if no matching record exists.
    """

    return get_impact_amount(risk_id, year_id, impact_type_id)


@_make_tool
def list_top_positive_impacts_tool(limit: int = 5) -> List[Tuple[str, int, int]]:  # type: ignore[override]
    """Return the largest positive impacts in the dataset.

    Args:
        limit: Maximum number of rows to return (default **5**).

    Returns:
        A list of tuples ``(risk_name, year, amount)`` sorted by descending
        *amount*.  This helper is *not* necessary for the official solution –
        it is provided mainly as a decoy.
    """

    return list_top_positive_impacts(limit)

###############################################################################
# Public collection imported by agent_runner.py
###############################################################################

TOOLS = [
    get_risk_id_tool,
    list_all_risk_names_tool,
    get_year_id_tool,
    list_available_years_tool,
    get_impact_type_id_tool,
    get_impact_amount_tool,
    list_top_positive_impacts_tool,
]
