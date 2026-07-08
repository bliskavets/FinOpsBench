from __future__ import annotations

"""Proxy module that exposes the low-level helpers from *tools_augmented.py*
wrapped as *smolagents* tools so that external clients (e.g. ``agent_runner.py``)
can plug them straight into a ``ToolCallingAgent``.

The public contract is the ``TOOLS`` list which contains **callables** already
decorated with ``@smolagents.tools.tool``.  If the *smolagents* package is not
available (e.g. during offline static analysis), a no-op decorator is used so
that the module can still be imported without raising ImportError.
"""

from typing import List, Optional

# ---------------------------------------------------------------------------
# 1️⃣  Import the raw helper functions implemented in *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_date_id,
    list_instrument_ids_for_metric_on_date,
    get_instrument_name,
    get_impact_value,
    get_average_impact_by_category,
    list_metric_types_for_instrument_on_date,
    get_random_instrument_id,
)

# ---------------------------------------------------------------------------
# 2️⃣  Import the decorator – fall back to a stub when smolagents is absent
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – allows execution without the lib

    def _make_tool(func=None, **_kwargs):  # type: ignore
        """Fallback no-op decorator that simply returns the underlying function."""

        if func is None:
            # Called with parameters: @_make_tool(**kwargs)
            def decorator(f):
                return f

            return decorator
        # Called directly: @_make_tool
        return func


# ---------------------------------------------------------------------------
# 3️⃣  Wrap every helper in a *smolagents* tool with detailed docstrings
# ---------------------------------------------------------------------------


@_make_tool
def get_date_id_tool(date_iso: str) -> Optional[int]:
    """Return the surrogate *date_id* for a calendar date.

    Args:
        date_iso: An ISO-8601 date string such as ``"2006-05-28"``.

    Returns:
        The internal integer identifier (``date_id``) or ``None`` if the date is
        absent from ``dim_date``.
    """

    return get_date_id(date_iso)


@_make_tool
def list_instrument_ids_for_metric_on_date_tool(
    date_id: int,
    *,
    metric_type: str = "fair_value",
) -> List[int]:
    """List all instrument identifiers that have *metric_type* data on *date_id*.

    Args:
        date_id: Surrogate key from ``dim_date`` identifying the calendar day.
        metric_type: Name of the metric column to filter on (default:
            ``"fair_value"``).

    Returns:
        List of integer ``instrument_id`` values that possess the metric entry
        on the supplied date.
    """

    return list_instrument_ids_for_metric_on_date(date_id, metric_type)


@_make_tool
def get_instrument_name_tool(instrument_id: int) -> Optional[str]:
    """Translate an instrument identifier into its human-readable name.

    Args:
        instrument_id: Surrogate key from ``dim_instrument``.

    Returns:
        The descriptive name for the instrument, or ``None`` if the identifier
        is unknown.
    """

    return get_instrument_name(instrument_id)


@_make_tool
def get_impact_value_tool(
    instrument_id: int,
    date_id: int,
    *,
    metric_type: str = "fair_value",
) -> Optional[float]:
    """Return the numeric impact value (in millions) for a metric entry.

    Args:
        instrument_id: Instrument surrogate key.
        date_id: Date surrogate key.
        metric_type: Which metric to retrieve (default: ``"fair_value"``).

    Returns:
        The impact expressed in millions of USD, or ``None`` if not available.
    """

    return get_impact_value(instrument_id, date_id, metric_type)


# ---------------------------------------------------------------------------
# ️4️⃣  Additional (distractor) helpers – still exposed for completeness
# ---------------------------------------------------------------------------


@_make_tool
def get_average_impact_by_category_tool(
    category: str,
    fiscal_year: int,
    *,
    metric_type: str = "fair_value",
) -> Optional[float]:
    """Return the average impact for an entire *category* in a *fiscal_year*.

    Args:
        category: A textual instrument category (e.g. ``"equity"`` or
            ``"fixed income"``).
        fiscal_year: Four-digit fiscal year, e.g. ``2006``.
        metric_type: Metric column to aggregate (default: ``"fair_value"``).

    Returns:
        The average impact (in millions) across all instruments that match the
        supplied filters, or ``None`` if no rows meet the criteria.
    """

    return get_average_impact_by_category(category, fiscal_year, metric_type)


@_make_tool
def list_metric_types_for_instrument_on_date_tool(
    instrument_id: int,
    date_id: int,
) -> List[str]:
    """Return every metric type stored for an instrument on a given date.

    Args:
        instrument_id: Surrogate key identifying the instrument.
        date_id: Surrogate key identifying the date.

    Returns:
        A list of metric-type strings available for the instrument on that day.
    """

    return list_metric_types_for_instrument_on_date(instrument_id, date_id)


@_make_tool
def get_random_instrument_id_tool(*, active_only: bool = True) -> Optional[int]:
    """Return a random ``instrument_id``.

    Args:
        active_only: If ``True`` (default) restricts the random draw to rows
            where ``active_flag = 1``.

    Returns:
        A random integer surrogate key, or ``None`` when no instrument matches
        the filter.
    """

    return get_random_instrument_id(active_only)


# ---------------------------------------------------------------------------
# 5️⃣  Public export – the list imported by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    get_date_id_tool,
    list_instrument_ids_for_metric_on_date_tool,
    get_instrument_name_tool,
    get_impact_value_tool,
    get_average_impact_by_category_tool,
    list_metric_types_for_instrument_on_date_tool,
    get_random_instrument_id_tool,
]
