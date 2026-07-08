from __future__ import annotations

"""tool_proxy.py

A compatibility shim that exposes the helpers defined in ``tools_augmented.py``
as *smolagents* tools.  The wrapped callables are exported via the ``TOOLS``
list so that ``agent_runner.py`` can import and use them directly.
"""

from typing import List

# ---------------------------------------------------------------------------
# External dependency – smolagents' ``tool`` decorator
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – evaluation infra will provide
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Make sure the SQLite DB (augmented schema) exists *before* importing helpers
# ---------------------------------------------------------------------------
try:
    from correct_plan_augmented import _ensure_augmented_db  # type: ignore
except ImportError:
    # Fallback no-op (DB might already exist). Any real call will fail loudly
    def _ensure_augmented_db() -> None:  # noqa: D401
        """Best-effort no-op DB initialiser (used only if import fails)."""
        return None

# Trigger DB creation / upgrade
_ensure_augmented_db()

# ---------------------------------------------------------------------------
# Import domain-level primitives (do the real work)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – import after DB ensured
    get_entity_id as _get_entity_id,
    list_years_for_entity as _list_years_for_entity,
    get_total_return as _get_total_return,
    percentage_change as _percentage_change,
    format_percentage as _format_percentage,
    # ---- optional / exploration helpers ----------------------------------
    list_entities_by_category as _list_entities_by_category,
    get_macro_indicator as _get_macro_indicator,
    latest_sentiment_score as _latest_sentiment_score,
)

# ---------------------------------------------------------------------------
# smolagents-compatible wrappers – each docstring **must** document *all*
# parameters so that JSON-schema generation succeeds.
# ---------------------------------------------------------------------------


@_make_tool
def get_entity_id_tool(entity_name: str) -> int:  # noqa: D401
    """Return the internal numeric identifier for a named entity.

    Args:
        entity_name (str): Human-readable name of the entity (e.g., "peer group").

    Returns:
        int: Primary-key id from the ``entities`` table.
    """

    return _get_entity_id(entity_name)


@_make_tool
def list_years_for_entity_tool(entity_id: int) -> List[int]:  # noqa: D401
    """List all fiscal years that have total-return data for an entity.

    Args:
        entity_id (int): Numeric identifier obtained via ``get_entity_id_tool``.

    Returns:
        List[int]: Sorted list of calendar years (e.g., ``[2012, 2013, 2014]``).
    """

    return _list_years_for_entity(entity_id)


@_make_tool
def get_total_return_tool(entity_id: int, year: int) -> float:  # noqa: D401
    """Fetch the total-return index value for a given *entity* and *year*.

    Args:
        entity_id (int): Numeric identifier of the entity.
        year (int): Calendar year to query (e.g., 2014).

    Returns:
        float: Total-return index value where 100 represents the initial $100 investment.
    """

    return _get_total_return(entity_id, year)


@_make_tool
def percentage_change_tool(start: float, end: float) -> float:  # noqa: D401
    """Compute the percentage change from *start* to *end*.

    Args:
        start (float): Starting numeric value.
        end (float): Ending numeric value.

    Returns:
        float: Percentage change expressed as a positive or negative number.
    """

    return _percentage_change(start, end)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 2, truncate: bool = False) -> str:  # noqa: D401,E501
    """Format a numeric value as a percentage string.

    Args:
        value (float): Raw percentage value (e.g., 27.73).
        decimals (int, optional): Number of decimal places to display. Defaults to 2.
        truncate (bool, optional): If ``True`` the number is truncated instead of rounded. Defaults to ``False``.

    Returns:
        str: Formatted percentage string (e.g., "27.73%").
    """

    return _format_percentage(value, decimals=decimals, truncate=truncate)


# ----------------------------
# Supplementary / noise tools
# ----------------------------


@_make_tool
def list_entities_by_category_tool(category: str = "index") -> List[str]:  # noqa: D401
    """Return entity names that belong to a specified *category*.

    Args:
        category (str, optional): Category label from the ``entities`` table. Defaults to ``"index"``.

    Returns:
        List[str]: Alphabetically-sorted entity names associated with the category.
    """

    return _list_entities_by_category(category)


@_make_tool
def get_macro_indicator_tool(indicator_name: str, date: str) -> float:  # noqa: D401
    """Retrieve a macro-economic indicator value (mostly a distraction).

    Args:
        indicator_name (str): Name of the macro indicator (e.g., "CPI").
        date (str): ISO date string in the form ``YYYY-MM-DD``.

    Returns:
        float: The indicator's numeric value.
    """

    return _get_macro_indicator(indicator_name, date)


@_make_tool
def latest_sentiment_score_tool(entity_name: str) -> float:  # noqa: D401
    """Return the most recent news-sentiment score for a given entity.

    Args:
        entity_name (str): Human-readable name of the entity.

    Returns:
        float: Sentiment score in the range [-1, 1].
    """

    return _latest_sentiment_score(entity_name)


# ---------------------------------------------------------------------------
# Public export expected by ``agent_runner.py``
# ---------------------------------------------------------------------------

TOOLS = [
    get_entity_id_tool,
    list_years_for_entity_tool,
    get_total_return_tool,
    percentage_change_tool,
    format_percentage_tool,
    # ---- optional / exploration helpers ----
    list_entities_by_category_tool,
    get_macro_indicator_tool,
    latest_sentiment_score_tool,
]