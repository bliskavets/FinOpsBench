from __future__ import annotations

"""tool_proxy.py

Expose the *augmented* tool-suite to HuggingFace's **smolagents** framework.
Every helper from ``tools_augmented.py`` is wrapped with the
``@smolagents.tools.tool`` decorator so that the LLM can discover its
signature and call it during reasoning.

smolagents validates docstrings very strictly: *every* parameter appearing in
the function signature **must** be documented in the docstring and there must
also be a *Returns* section.  Failure to do so raises a
``DocstringParsingException`` at import-time.  The wrappers below therefore
follow the recommended Google-style format, listing **all** arguments & the
return value.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_securities,
    find_security_id,
    get_reporting_period_id,
    get_quarter_metric,
    get_daily_close,
    compute_percentage_change,
)

###############################################################################
#                                WRAPPERS                                    #
###############################################################################

@_make_tool
def list_securities_tool() -> List[Tuple[int, str, str, str]]:
    """Return the list of all securities contained in the database.

    Returns:
        list[tuple]: Each tuple contains ``(id, ticker, share_class, name)``.
    """
    return list_securities()


@_make_tool
def find_security_id_tool(*, ticker: Optional[str] = None, share_class: Optional[str] = None) -> Optional[int]:
    """Resolve the internal ``security_id`` for a security.

    Exactly **one** of ``ticker`` *or* ``share_class`` must be provided.  If
    both are supplied, the ``ticker`` takes precedence.

    Args:
        ticker (str | None): Stock-ticker symbol, e.g. ``"CLASSA"``.
        share_class (str | None): Share-class designator, e.g. ``"A"``. Ignored
            when *ticker* is supplied.

    Returns:
        int | None: The matching ``security_id`` or ``None`` when no match is
        found.
    """
    return find_security_id(ticker=ticker, share_class=share_class)


@_make_tool
def get_reporting_period_id_tool(security_id: int, year: int, quarter: str) -> Optional[int]:
    """Return the identifier of a reporting period.

    Args:
        security_id (int): Identifier obtained from
            :pyfunc:`find_security_id_tool`.
        year (int): Fiscal year (e.g. ``2007``).
        quarter (str): Quarter label – one of ``"Q1"``, ``"Q2"``, ``"Q3"`` or
            ``"Q4"``.

    Returns:
        int | None: ``period_id`` or ``None`` if the period is not present.
    """
    return get_reporting_period_id(security_id, year=year, quarter=quarter)


@_make_tool
def get_quarter_metric_tool(period_id: int, metric: str = "high") -> Optional[float]:
    """Fetch a quarterly share-price metric.

    Args:
        period_id (int): Identifier returned by
            :pyfunc:`get_reporting_period_id_tool`.
        metric (str, optional): Either ``"high"`` or ``"low"``. Defaults to
            ``"high"``.

    Returns:
        float | None: The requested price or ``None`` if unavailable.
    """
    return get_quarter_metric(period_id, metric=metric)


@_make_tool
def get_daily_close_tool(security_id: int, trade_date: str) -> Optional[float]:
    """Return the closing price for a security on a specific trade date.

    Args:
        security_id (int): Internal identifier of the security.
        trade_date (str): ISO date in the form ``YYYY-MM-DD``.

    Returns:
        float | None: Closing price on the given date, or ``None`` when the
        record is missing.
    """
    return get_daily_close(security_id, trade_date)


@_make_tool
def compute_percentage_change_tool(start_price: float, end_price: float, dec_places: int = 1) -> str:
    """Compute the percentage change between two share prices.

    Args:
        start_price (float): Initial price (denominator).
        end_price (float): Final price (numerator).
        dec_places (int, optional): Number of decimal places to round to.
            Defaults to ``1``.

    Returns:
        str: Percentage change formatted as a string, e.g. ``"-17.4%"``.
    """
    return compute_percentage_change(start_price, end_price, dec_places=dec_places)


###############################################################################
#                           AGGREGATED TOOL LIST                             #
###############################################################################

TOOLS = [
    list_securities_tool,
    find_security_id_tool,
    get_reporting_period_id_tool,
    get_quarter_metric_tool,
    get_daily_close_tool,
    compute_percentage_change_tool,
]
