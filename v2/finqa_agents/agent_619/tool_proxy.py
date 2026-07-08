from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose a curated list of *smolagents*-compatible tools for the evaluation
harness (``agent_runner.py``).

The heavy-lifting helpers live in ``tools_augmented.py``.  This file merely:
1. Patches that module so it points at the correct SQLite database
   (``synthetic_finance.db``).
2. Wraps each helper with ``@smolagents.tools.tool`` so *smolagents* can build
   an OpenAI-function JSON schema.
3. Collects the wrapped callables into the public ``TOOLS`` list imported by
   the runner.
"""

from pathlib import Path
from typing import Any, Dict, List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# 0️⃣  Patch the *tools_augmented* module so the DB path is correct
# ---------------------------------------------------------------------------
import tools_augmented as _t  # noqa: E402 – import early so we can patch

_EXPECTED_DB = Path(__file__).parent / "synthetic_finance.db"
if getattr(_t, "_DB_PATH", None) != _EXPECTED_DB:
    _t._DB_PATH = _EXPECTED_DB  # type: ignore[attr-defined]
    # Clear any stale connection cached by lru_cache inside tools_augmented
    if hasattr(_t, "_get_connection") and hasattr(_t._get_connection, "cache_clear"):
        _t._get_connection.cache_clear()  # type: ignore[attr-defined]

# ---------------------------------------------------------------------------
# 1️⃣  Import the actual business-logic helpers (after patching path)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402, module is now configured correctly
    find_executive_id_by_name,
    get_option_grant_details,
    get_exercise_price_for_year,
    compute_dollar_value,
    convert_to_millions,
    # Distractors – included to replicate the full public surface
    list_equity_plans,
    get_total_other_compensation,
)

# ---------------------------------------------------------------------------
# 2️⃣  Wrap each helper with @_make_tool and supply *fully-specified* docstrings
# ---------------------------------------------------------------------------


@_make_tool
def find_executive_id_by_name_tool(name: str) -> Optional[int]:
    """Resolve an executive's **internal** identifier.

    Args:
        name: Full name of the executive exactly (or very closely) as it
              appears in the report text; comparison is case-insensitive and
              whitespace-tolerant.

    Returns:
        The integer ``executive_id`` if a unique match is found; otherwise
        ``None``.
    """

    return find_executive_id_by_name(name)


@_make_tool
def get_option_grant_details_tool(executive_id: int, grant_year: int) -> Optional[Dict[str, Any]]:
    """Fetch option-grant metadata for one executive in one year.

    Args:
        executive_id: Numerical identifier obtained via
            ``find_executive_id_by_name_tool``.
        grant_year:   Calendar year whose grants should be examined (e.g.
            ``2008``).

    Returns:
        * A dict that **always** contains the key ``"option_count"`` with the
          total number of option shares granted in *grant_year*.
        * ``None`` if the executive received **no** grants in that year.
    """

    return get_option_grant_details(executive_id, grant_year)


@_make_tool
def get_exercise_price_for_year_tool(year: int) -> float:
    """Return the official exercise price that applies to *year*.

    Args:
        year: Calendar year for which the exercise price (USD per share) is
              requested.

    Returns:
        The exercise-price figure as a floating-point number (USD).
    """

    return get_exercise_price_for_year(year)


@_make_tool
def compute_dollar_value_tool(option_count: int, exercise_price: float) -> float:
    """Compute the *gross* dollar value of an option grant.

    Args:
        option_count: Total number of option shares granted.
        exercise_price: Exercise price per share (USD) that applies to the
            grant year.

    Returns:
        ``option_count × exercise_price`` expressed in US dollars.
    """

    return compute_dollar_value(option_count, exercise_price)


@_make_tool
def convert_to_millions_tool(dollar_amount: float, precision: int = 1) -> float:
    """Convert a large dollar figure to *millions*.

    Args:
        dollar_amount: Amount in plain US dollars that should be scaled.
        precision: Number of decimal places to keep in the returned value
            (defaults to **1**, i.e. tenths of a million).

    Returns:
        The amount expressed in millions of dollars, rounded per *precision*.
    """

    return convert_to_millions(dollar_amount, precision)


# ---------------------------------------------------------------------------
# 3️⃣  Extra / distraction tools – not needed for the core answer but provided
#     so the agent's search space matches the real environment.
# ---------------------------------------------------------------------------


@_make_tool
def list_equity_plans_tool() -> List[List[Any]]:
    """List all equity-compensation plans in the database.

    Args:
        None

    Returns:
        A list where each element is ``[plan_id, plan_name]``.
    """

    return list_equity_plans()


@_make_tool
def get_total_other_compensation_tool(executive_id: int, year: int) -> float:
    """Retrieve an executive's *non-equity* compensation for a given year.

    Args:
        executive_id: Internal identifier of the executive.
        year: Calendar year for which the compensation total is desired.

    Returns:
        Total other compensation (USD) paid to *executive_id* in *year*.
    """

    return get_total_other_compensation(executive_id, year)


# ---------------------------------------------------------------------------
# 4️⃣  Public list imported by ``agent_runner.py``
# ---------------------------------------------------------------------------

TOOLS = [
    # Primary path-to-answer helpers
    find_executive_id_by_name_tool,
    get_option_grant_details_tool,
    get_exercise_price_for_year_tool,
    compute_dollar_value_tool,
    convert_to_millions_tool,
    # Distractors
    list_equity_plans_tool,
    get_total_other_compensation_tool,
]
