from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the helper functions in *tools_augmented.py* as callable tools for
HuggingFace’s **smolagents**.  Each wrapper is a very thin adapter – its only
job is to attach a rich docstring so that *smolagents* can auto-generate a JSON
schema from the signature / docstring pair.  All public wrappers are collected
into the list `TOOLS`, which is imported by *agent_runner.py*.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_instruments,
    list_value_types,
    get_financial_metric,
    get_cds_metric,
    get_commercial_paper_metric,
    compute_percent_change,
    round_and_format_percent,
)

###############################################################################
# Thin wrappers (docstrings expanded for JSON-schema extraction)              #
###############################################################################


@_make_tool
def list_all_instruments_tool() -> List[str]:
    """Return **all** instrument names stored in the finance SQLite database.

    Args:
        None

    Returns:
        List[str]: Example – ``["CDS", "CommercialPaper", "Repos"]``.
    """

    return list_all_instruments()


@_make_tool
def list_value_types_tool(instrument: Optional[str] = None) -> List[str]:
    """List the distinct *value_type* identifiers present in the database.

    Args:
        instrument (str, optional): If supplied, the returned list is filtered
            to value-types associated with that instrument.  If *None* (the
            default) the union across **all** instruments is returned.

    Returns:
        List[str]: Example – ``["average_excluded", "period_end_excluded"]``.
    """

    return list_value_types(instrument)


@_make_tool
def get_financial_metric_tool(year: int, instrument: str, value_type: str) -> float:
    """Fetch a metric from *financial_metrics* for any instrument / value-type.

    Args:
        year (int): Calendar year (e.g., ``2014``).
        instrument (str): Instrument name (e.g., ``"CDS"``).
        value_type (str): Metric subtype (e.g., ``"average_excluded"``).

    Returns:
        float: Amount in **billions of USD** corresponding to the key triple
        *(year, instrument, value_type)*.
    """

    return get_financial_metric(year, instrument, value_type)


@_make_tool
def get_cds_metric_tool(year: int, value_type: str = "average_excluded") -> float:
    """Convenience wrapper for *Certificates of Deposit* (instrument "CDS").

    Args:
        year (int): Calendar year of interest.
        value_type (str, optional): Metric subtype to retrieve.  Defaults to
            ``"average_excluded"``.

    Returns:
        float: Amount (billions USD) for the requested CDS metric.
    """

    return get_cds_metric(year, value_type)


@_make_tool
def get_commercial_paper_metric_tool(
    year: int, value_type: str = "average_excluded"
) -> float:
    """Retrieve a *Commercial Paper* metric (mostly a distractor helper).

    Args:
        year (int): Calendar year.
        value_type (str, optional): Metric subtype.  Defaults to
            ``"average_excluded"``.

    Returns:
        float: Amount (billions USD) for the specified Commercial-Paper metric.
    """

    return get_commercial_paper_metric(year, value_type)


@_make_tool
def compute_percent_change_tool(new_value: float, old_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value (float): Later value in the comparison.
        old_value (float): Earlier value in the comparison.

    Returns:
        float: Percentage change (unrounded).  Example – ``174.8``.
    """

    return compute_percent_change(new_value, old_value)


@_make_tool
def round_and_format_percent_tool(value: float) -> str:
    """Round a numeric percent to the nearest whole number and append "%".

    Args:
        value (float): Percentage value, e.g., ``174.8``.

    Returns:
        str: Rounded and formatted percent string, e.g., ``"175%"``.
    """

    return round_and_format_percent(value)


###############################################################################
# Public list consumed by agent_runner.py                                     #
###############################################################################

TOOLS = [
    list_all_instruments_tool,
    list_value_types_tool,
    get_financial_metric_tool,
    get_cds_metric_tool,
    get_commercial_paper_metric_tool,
    compute_percent_change_tool,
    round_and_format_percent_tool,
]
