from __future__ import annotations

"""tool_proxy.py – Exposes the augmented finance tools to *smolagents*

agent_runner.py expects to ``import TOOLS`` from this module.  Each entry in
``TOOLS`` is a callable wrapped by the ``@tool`` decorator provided by the
*smolagents* library so that the agent can invoke it via the function-calling
API of the underlying LLM.

All wrapped callables simply delegate to their counterparts defined in
``tools_augmented.py`` but provide *complete* Google-style docstrings so that
smolagents can automatically derive the JSON schema required for tool calls.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
#  Low-level helpers we want to expose
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_rsu_record_id,
    list_metric_names,
    get_metric_value,
    get_units_thousands_by_record,
    get_fair_value_by_record,
    multiply,
    get_peer_total_return,
    average_peer_return,
)

###############################################################################
#  Primary task tools
###############################################################################

@_make_tool
def find_rsu_record_id_tool(row_label: str, as_of_date: Optional[str] = None) -> Optional[int]:
    """Return the primary-key identifier of a disclosure row.

    Args:
        row_label: Text label of the disclosure row (e.g. ``"nonvested"`` or
            ``"granted"``).
        as_of_date: ISO-8601 date (``YYYY-MM-DD``) that qualifies *row_label* or
            ``None`` when the row is not tied to a particular date.

    Returns:
        The integer ``id`` of the matching record, or ``None`` if no row with
        the specified criteria exists.
    """

    return find_rsu_record_id(row_label, as_of_date)


@_make_tool
def list_metric_names_tool(record_id: int) -> List[str]:
    """List the metric names available for an RSU disclosure record.

    Args:
        record_id: The primary-key identifier obtained from
            :pyfunc:`find_rsu_record_id_tool`.

    Returns:
        A list of metric names such as ``["units_thousands", "fair_value"]``.
    """

    return list_metric_names(record_id)


@_make_tool
def get_metric_value_tool(record_id: int, metric_name: str) -> Optional[float]:
    """Retrieve a numeric metric value for a disclosure record.

    Args:
        record_id: Identifier of the RSU disclosure record.
        metric_name: Name of the metric to fetch (e.g. ``"fair_value"``).

    Returns:
        The metric value as a ``float`` or ``None`` if the metric does not
        exist for the given record.
    """

    return get_metric_value(record_id, metric_name)


@_make_tool
def get_units_thousands_by_record_tool(record_id: int) -> Optional[float]:
    """Return the *units_thousands* metric for the specified record.

    Args:
        record_id: Primary-key identifier of the RSU disclosure record whose
            ``units_thousands`` metric should be returned.

    Returns:
        The number of RSU units expressed in thousands, or ``None`` if the
        metric is missing.
    """

    return get_units_thousands_by_record(record_id)


@_make_tool
def get_fair_value_by_record_tool(record_id: int) -> Optional[float]:
    """Return the *fair_value* metric (USD per unit) for the record.

    Args:
        record_id: Primary-key identifier of the RSU disclosure record.

    Returns:
        Weighted-average fair value per unit as a ``float``, or ``None`` if the
        metric is not available.
    """

    return get_fair_value_by_record(record_id)


@_make_tool
def multiply_tool(a: float, b: float) -> float:
    """Return the mathematical product of two numbers.

    Args:
        a: First operand.
        b: Second operand.

    Returns:
        The value ``a * b``.
    """

    return multiply(a, b)

###############################################################################
#  Decoy / distraction tools – not required for the optimal reasoning path
###############################################################################

@_make_tool
def get_peer_total_return_tool(peer_symbol: str, report_date: str) -> Optional[float]:
    """Return total shareholder return for a peer company (decoy).

    Args:
        peer_symbol: Ticker symbol of the peer company (e.g. ``"COMP1"``).
        report_date: ISO-8601 date string such as ``"2009-12-31"``.

    Returns:
        Return percentage as a ``float`` or ``None`` when the data is absent.
    """

    return get_peer_total_return(peer_symbol, report_date)


@_make_tool
def average_peer_return_tool(report_date: str) -> Optional[float]:
    """Compute the average peer-group return for the specified date (decoy).

    Args:
        report_date: ISO-8601 date string (e.g. ``"2009-12-31"``).

    Returns:
        Average total return across all peer companies, or ``None`` if no data
        exists for *report_date*.
    """

    return average_peer_return(report_date)


# ---------------------------------------------------------------------------
#  Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    find_rsu_record_id_tool,
    list_metric_names_tool,
    get_metric_value_tool,
    get_units_thousands_by_record_tool,
    get_fair_value_by_record_tool,
    multiply_tool,
    # Decoys
    get_peer_total_return_tool,
    average_peer_return_tool,
]
