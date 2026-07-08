"""tool_proxy.py – adapts functions in tools_augmented.py so that
smolagents’ ToolCallingAgent (used by agent_runner.py) can invoke them.

For every callable exported by tools_augmented.py that might be helpful to the
LLM, we create a thin wrapper decorated with `@_make_tool`.  The wrappers only
forward positional/keyword arguments but add rich doc-strings so that
smolagents can auto-generate JSON schemas.
"""
from __future__ import annotations

from typing import List

# ---------------------------------------------------------------------------
# Import *business-logic* functions from the synthetic tool-kit
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_share_repurchase_program_names,
    find_program_id_by_keyword,
    get_cumulative_shares_mn,
    get_cumulative_cash_bn,
    convert_bn_to_mn,
    compute_ratio_shares_per_usd,
    ratio_to_percentage,
    get_program_authorization_bn,
)

# ---------------------------------------------------------------------------
# Import the decorator used by HuggingFace smolagents – fall back to a no-op
# when the package is not available (e.g. during offline unit-testing).
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ModuleNotFoundError:  # pragma: no cover – local/off-line execution

    def _make_tool(fn=None, **_):  # type: ignore
        """Fallback decorator that returns the function unchanged."""

        if fn is None:
            return lambda f: f  # decorator used with @ syntax but w/o parens
        return fn

# ---------------------------------------------------------------------------
# 1️⃣  Programme-level discovery utilities (some are distractions!)
# ---------------------------------------------------------------------------


@_make_tool
def list_share_repurchase_program_names_tool() -> List[str]:
    """List the names of **all** share-repurchase programmes stored in the DB.

    Args:
        None
    Returns:
        A list containing programme names sorted by their internal id.
    """

    return list_share_repurchase_program_names()


@_make_tool
def find_program_id_by_keyword_tool(keyword: str) -> int:
    """Return the *program_id* whose name contains ``keyword`` (case-insensitive).

    Args:
        keyword: Sub-string to search for inside programme names (e.g. "2010").

    Returns:
        Integer identifier of the first matching programme.
    """

    return find_program_id_by_keyword(keyword)


# ---------------------------------------------------------------------------
# 2️⃣  Answer-critical cumulative metrics
# ---------------------------------------------------------------------------


@_make_tool
def get_cumulative_shares_mn_tool(program_id: int, as_of_date: str) -> float:
    """Retrieve cumulative shares repurchased for a programme/date.

    Args:
        program_id: Numeric id of the share-repurchase programme.
        as_of_date: ISO-8601 date string – the figure is inclusive of this date.

    Returns:
        Shares repurchased, expressed in **millions**.
    """

    return get_cumulative_shares_mn(program_id, as_of_date)


@_make_tool
def get_cumulative_cash_bn_tool(program_id: int, as_of_date: str) -> float:
    """Retrieve cumulative cash spent for a programme/date.

    Args:
        program_id: Numeric id of the share-repurchase programme.
        as_of_date: ISO-8601 date string – the figure is inclusive of this date.

    Returns:
        Cash spent, expressed in **billions** of USD.
    """

    return get_cumulative_cash_bn(program_id, as_of_date)


# ---------------------------------------------------------------------------
# 3️⃣  Unit-conversion & numeric utilities
# ---------------------------------------------------------------------------


@_make_tool
def convert_bn_to_mn_tool(amount_bn: float) -> float:
    """Convert an amount from **billions** to **millions** (×1 000).

    Args:
        amount_bn: Monetary value in billions of USD.

    Returns:
        Same value expressed in millions of USD.
    """

    return convert_bn_to_mn(amount_bn)


@_make_tool
def compute_ratio_shares_per_usd_tool(shares_mn: float, cash_mn: float) -> float:
    """Compute the raw shares-per-USD ratio on a million/million basis.

    Args:
        shares_mn: Shares repurchased (millions).
        cash_mn:   Cash spent (millions of USD).

    Returns:
        Dimensionless ratio «shares_mn / cash_mn».
    """

    return compute_ratio_shares_per_usd(shares_mn, cash_mn)


@_make_tool
def ratio_to_percentage_tool(ratio: float, decimals: int = 1) -> str:
    """Format a numeric ratio as a percentage string.

    Args:
        ratio:     Ratio to convert (e.g. 0.013).
        decimals:  Number of decimal places in the output.

    Returns:
        Percentage string, e.g. "1.3%".
    """

    return ratio_to_percentage(ratio, decimals)


# ---------------------------------------------------------------------------
# 4️⃣  Additional – potentially distracting – tool
# ---------------------------------------------------------------------------


@_make_tool
def get_program_authorization_bn_tool(program_id: int) -> float:
    """Return the total board-authorised ceiling for the given programme.

    Args:
        program_id: Numeric id of the share-repurchase programme.

    Returns:
        Authorised amount, in **billions** of USD.
    """

    return get_program_authorization_bn(program_id)


# ---------------------------------------------------------------------------
# 5️⃣  Assemble the list that agent_runner.py expects
# ---------------------------------------------------------------------------

TOOLS = [
    list_share_repurchase_program_names_tool,
    find_program_id_by_keyword_tool,
    get_cumulative_shares_mn_tool,
    get_cumulative_cash_bn_tool,
    convert_bn_to_mn_tool,
    compute_ratio_shares_per_usd_tool,
    ratio_to_percentage_tool,
    get_program_authorization_bn_tool,
]
