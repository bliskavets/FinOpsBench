from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin *adapter* layer that exposes the helper functions defined in
`tools_augmented.py` to HuggingFace’s **smolagents** runtime.
Each helper is wrapped in a shim decorated with `@_make_tool`, which
allows the agent to discover argument schemas automatically.

The public variable `TOOLS` is the ordered list of tool callables that
`agent_runner.py` expects to import.
"""

from typing import Optional, List, Dict, Any

# ---------------------------------------------------------------------------
# 1️⃣  Make sure the augmented synthetic DB exists **before** any tool that
#     queries it gets imported/executed.  Re-building is idempotent – if the
#     DB already has the right schema it will simply be recreated from scratch.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import build_database  # type: ignore

DB_FILE = "synthetic_finance.db"
build_database(DB_FILE)

# ---------------------------------------------------------------------------
# 2️⃣  Import the low-level helper functions that do the actual work.
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_company_id_by_ticker,
    get_latest_dividend_id_before,
    get_dividend_per_share,
    get_latest_holder_count_before,
    multiply,
    get_latest_close_price,
    get_board_meeting_summaries,
)

# ---------------------------------------------------------------------------
# 3️⃣  Wrap every helper with the `@tool` decorator provided by smolagents so
#     their signatures & docstrings are converted into JSON schemas that the
#     model can see.
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool  # alias keeps the wrapper terse


@_make_tool
def find_company_id_by_ticker_tool(ticker: str) -> Optional[int]:
    """Return the internal ``company_id`` corresponding to a stock *ticker*.

    Args:
        ticker: Public market symbol, e.g. ``"AAPL"``.

    Returns:
        The integer company identifier if the ticker exists, otherwise ``None``.
    """

    return find_company_id_by_ticker(ticker)


@_make_tool
def get_latest_dividend_id_before_tool(company_id: int, date_iso: str) -> Optional[int]:
    """Return the ``dividends.id`` for the most recent announcement **on/≤** ``date_iso``.

    Args:
        company_id: The internal company id obtained from ``companies`` table.
        date_iso: Cut-off date in *YYYY-MM-DD* format.

    Returns:
        The integer dividend id, or ``None`` if no announcement exists before the date.
    """

    return get_latest_dividend_id_before(company_id, date_iso)


@_make_tool
def get_dividend_per_share_tool(dividend_id: int) -> float:
    """Return the cash amount paid *per share* for a given dividend.

    Args:
        dividend_id: Primary key of a record in the ``dividends`` table.

    Returns:
        The per-share cash dividend in USD.
    """

    return get_dividend_per_share(dividend_id)


@_make_tool
def get_latest_holder_count_before_tool(company_id: int, date_iso: str) -> Optional[int]:
    """Return the most recent ``holder_count`` disclosed **on/≤** ``date_iso``.

    Args:
        company_id: Internal identifier for the company.
        date_iso: Reference date in *YYYY-MM-DD* format.

    Returns:
        Number of holders, or ``None`` if no disclosure exists before the date.
    """

    return get_latest_holder_count_before(company_id, date_iso)


@_make_tool
def multiply_tool(a: float, b: float) -> float:
    """Multiply two numbers and round the product to two decimals.

    Args:
        a: First factor.
        b: Second factor.

    Returns:
        ``a × b`` rounded to two decimal places.
    """

    return multiply(a, b)


# ------------------------------ Noise / context tools ------------------------------

@_make_tool
def get_latest_close_price_tool(company_id: int, date_iso: str) -> Optional[float]:
    """Return the stock's closing price for the latest trading day **on/≤** ``date_iso``.

    Args:
        company_id: Internal company identifier.
        date_iso: Target date in *YYYY-MM-DD* format.

    Returns:
        The closing price as a float, or ``None`` if unavailable.
    """

    return get_latest_close_price(company_id, date_iso)


@_make_tool
def get_board_meeting_summaries_tool(company_id: int) -> List[Dict[str, Any]]:
    """Fetch textual summaries of board meetings for the specified company.

    Args:
        company_id: Internal company identifier.

    Returns:
        A list of dictionaries; each dict contains ``meeting_date`` and ``summary`` keys.
    """

    return get_board_meeting_summaries(company_id)


# ---------------------------------------------------------------------------
# 4️⃣  Public registry consumed by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    find_company_id_by_ticker_tool,
    get_latest_dividend_id_before_tool,
    get_dividend_per_share_tool,
    get_latest_holder_count_before_tool,
    multiply_tool,
    get_latest_close_price_tool,       # distraction
    get_board_meeting_summaries_tool,  # distraction
]
