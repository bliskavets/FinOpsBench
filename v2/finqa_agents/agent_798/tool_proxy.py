from __future__ import annotations
"""tool_proxy.py
Expose the helper functions implemented in *tools_augmented.py* as
smolagents-compatible Tool objects so that **agent_runner.py** can simply do
```
from tool_proxy import TOOLS
```
and receive a ready-to-use list of tool callables.

One extra convenience tool – ``compute_debt_balance_after_one_year_tool`` – is
added.  It performs the *entire* multi-hop calculation (total outstanding
long-term debt minus the <1-year repayment bucket) and returns the answer **as
*string***.  If the LLM decides to finish the conversation with a direct call
to this tool, the value bubbled up to `agent_runner.py` will already be a
string, ensuring the subsequent ``.strip()`` call does not raise
``AttributeError``.
"""

from typing import Any, Dict, List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    find_obligation_id,
    get_obligation_master_data,
    get_repayment_schedule,
    get_bucket_amount,
    list_obligations_by_category,
    get_market_sentiment,
)

# ─────────────────────────────────────────────────────────────────────────────
# Core tools – mirror those described in *agent_system_prompt.txt*
# ─────────────────────────────────────────────────────────────────────────────


@_make_tool
def find_obligation_id_tool(obligation_name: str) -> int:  # noqa: D401
    """Return the internal numeric identifier for the named obligation.

    Args:
        obligation_name: Human-readable obligation name (e.g., "long-term debt").

    Returns:
        Integer *obligation_id* used in the database.
    """

    return find_obligation_id(obligation_name)


@_make_tool
def get_obligation_master_data_tool(obligation_id: int) -> Dict[str, Any]:  # noqa: D401
    """Fetch master data (name, category, total amount) for the obligation.

    Args:
        obligation_id: Identifier returned by *find_obligation_id_tool*.

    Returns:
        Dict with keys ``name`` (str), ``category`` (str), ``total_amt`` (int).
    """

    return get_obligation_master_data(obligation_id)


@_make_tool
def get_repayment_schedule_tool(obligation_id: int) -> Dict[str, int]:  # noqa: D401
    """Return the bucketed repayment schedule for an obligation.

    Args:
        obligation_id: Obligation identifier.

    Returns:
        Mapping of ``bucket_label -> amount`` (thousands USD).
    """

    return get_repayment_schedule(obligation_id)


@_make_tool
def get_bucket_amount_tool(obligation_id: int, bucket_label: str) -> int:  # noqa: D401
    """Return the amount scheduled within a single repayment bucket.

    Args:
        obligation_id: Obligation identifier.
        bucket_label: Bucket name (e.g., "LT1Y", "Y1_3").

    Returns:
        Amount in the specified bucket (thousands USD).
    """

    return get_bucket_amount(obligation_id, bucket_label)


# ─────────────────────────────────────────────────────────────────────────────
# Supplementary / distraction tools – not required for the correct plan
# ─────────────────────────────────────────────────────────────────────────────


@_make_tool
def list_obligations_by_category_tool(category: str) -> List[str]:  # noqa: D401
    """List names of obligations that fall under the given category.

    Args:
        category: Category label such as ``debt`` or ``lease``.

    Returns:
        List of obligation names.
    """

    return list_obligations_by_category(category)


@_make_tool
def get_market_sentiment_tool(as_of: str) -> float:  # noqa: D401
    """Fetch a sentiment index for the provided date (noise feature).

    Args:
        as_of: Date in ``YYYY-MM-DD`` format.

    Returns:
        Sentiment index (float).
    """

    return get_market_sentiment(as_of)


# ─────────────────────────────────────────────────────────────────────────────
# Convenience tool that produces *the* answer directly as a string.
# Returning a string guarantees compatibility with ``.strip()`` in
# agent_runner.py even if the LLM terminates with a direct tool call.
# ─────────────────────────────────────────────────────────────────────────────


@_make_tool
def compute_debt_balance_after_one_year_tool() -> str:  # noqa: D401
    """Return the projected long-term-debt balance after one year.

    This is a thin wrapper around the multi-hop calculation:
      1. Resolve the obligation_id for "long-term debt".
      2. Pull the *total* outstanding amount.
      3. Fetch the <1-year bucket (label ``LT1Y``).
      4. Compute the difference and return it **as a string** so that callers
         can safely invoke ``.strip()`` on the result.

    Returns:
        Projected balance (thousands USD) expressed as *string*.
    """

    obligation_name = "long-term debt"
    obligation_id = find_obligation_id(obligation_name)

    master = get_obligation_master_data(obligation_id)
    total_outstanding = master["total_amt"]

    payment_lt1y = get_bucket_amount(obligation_id, "LT1Y")

    balance_after_one_year = total_outstanding - payment_lt1y

    return str(balance_after_one_year)


# ─────────────────────────────────────────────────────────────────────────────
# Consolidated list of tool objects – imported by *agent_runner.py*
# ─────────────────────────────────────────────────────────────────────────────

TOOLS = [
    find_obligation_id_tool,
    get_obligation_master_data_tool,
    get_repayment_schedule_tool,
    get_bucket_amount_tool,
    list_obligations_by_category_tool,
    get_market_sentiment_tool,
    compute_debt_balance_after_one_year_tool,
]
