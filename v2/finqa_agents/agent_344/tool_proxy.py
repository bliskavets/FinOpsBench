from __future__ import annotations

"""tool_proxy.py

Expose the helper functions defined in *tools_augmented.py* as `smolagents`-
compatible tools so that `agent_runner.py` can import and use them.  Each tool
MUST contain a Google-style docstring with explicit **Args** / **Returns**
sections because `smolagents` parses the docstrings to build a JSON schema.  A
missing section (or undocumented argument) will raise a
`DocstringParsingException` at import time.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level helpers imported from the synthetic finance toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_vesting_buckets,
    list_nonzero_buckets_for_plan,
    get_bucket_numeric_year,
    get_shares_for_plan_and_bucket,
    get_daily_close,  # → distraction / optional
)

###############################################################################
# Wrap each helper in @_make_tool so the LLM can invoke it via function calls
###############################################################################


@_make_tool
def list_all_vesting_buckets_tool() -> List[str]:
    """Return every vesting-bucket name that exists in the database.

    The buckets are returned in **alphabetical** order so that an agent can
    iterate deterministically.

    Returns:
        List[str]: A list of bucket names (e.g. ["2017", "2018", …, "thereafter"].)
    """

    return list_all_vesting_buckets()


@_make_tool
def list_nonzero_buckets_for_plan_tool(plan: str) -> List[str]:
    """Return all vesting buckets that contain a non-zero share count for *plan*.

    Args:
        plan (str): The restricted-stock plan identifier (e.g. "PlanA").

    Returns:
        List[str]: Bucket names whose share count for *plan* is not zero.
    """

    return list_nonzero_buckets_for_plan(plan)


@_make_tool
def get_bucket_numeric_year_tool(bucket_name: str) -> int:
    """Convert *bucket_name* to an integer year for chronological comparison.

    Non-numeric buckets such as "thereafter" are mapped to **9999** which is
    later than any explicit calendar year in the dataset.

    Args:
        bucket_name (str): The vesting bucket identifier (e.g. "2020", "thereafter").

    Returns:
        int: An integer representing the chronological order of the bucket.
    """

    return get_bucket_numeric_year(bucket_name)


@_make_tool
def get_shares_for_plan_and_bucket_tool(plan: str, bucket_name: str) -> int:
    """Return the number of shares scheduled to vest for *plan* in *bucket*.

    Args:
        plan (str): Restricted-stock plan name (e.g. "PlanA").
        bucket_name (str): Vesting bucket identifier (e.g. "2021", "thereafter").

    Returns:
        int: The count of restricted shares that will vest for the specified
            plan and bucket.
    """

    return get_shares_for_plan_and_bucket(plan, bucket_name)


###############################################################################
# Optional / decoy tool – not required for the optimal reasoning path
###############################################################################


@_make_tool
def get_daily_close_tool(symbol: str, trade_date: str) -> float:
    """Return the (irrelevant) closing price for *symbol* on *trade_date*.

    This tool exists purely as distraction; it is **not** necessary for solving
    the restricted-shares question but is exposed to keep the interface
    identical to the original environment.

    Args:
        symbol (str): Stock ticker symbol (e.g. "KMI").
        trade_date (str): Trade date in ISO format (YYYY-MM-DD).

    Returns:
        float: The closing price of *symbol* on *trade_date*.
    """

    return get_daily_close(symbol, trade_date)


# ---------------------------------------------------------------------------
# Public list consumed by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_vesting_buckets_tool,
    list_nonzero_buckets_for_plan_tool,
    get_bucket_numeric_year_tool,
    get_shares_for_plan_and_bucket_tool,
    get_daily_close_tool,  # decoy
]
