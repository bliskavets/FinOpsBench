from __future__ import annotations

"""tool_proxy.py – exposes database helpers as *smolagents* tools
-----------------------------------------------------------------
This module performs three jobs:
1.  Makes sure the synthetic SQLite database required by the helpers exists
    (regenerates it if missing).
2.  Imports the pure-Python helper functions from *tools_augmented.py*.
3.  Wraps every helper with `@_make_tool` so that a HuggingFace *smolagents*
    `ToolCallingAgent` can call them.

The list `TOOLS` is imported by *agent_runner.py* and must therefore contain
**all** tool callables.
"""

import os
from typing import List, Optional

# ---------------------------------------------------------------------------
# 1️⃣  Ensure the database is present before any tool call happens
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_augmented_db  # noqa: E402

_DB_PATH = "synthetic_finance.db"
if not os.path.exists(_DB_PATH):
    # Create (or overwrite) the database so that the underlying helpers work.
    create_augmented_db(_DB_PATH)

# ---------------------------------------------------------------------------
# 2️⃣  Import the underlying helper functions that actually talk to the DB
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402
    get_plan_ids_by_approval,
    get_plan_name,
    get_number_issued,
    get_number_remaining,
    list_metric_codes,
    compute_remaining_portion,
    get_number_cancelled,
    get_number_exercised,
)

# ---------------------------------------------------------------------------
# 3️⃣  Wrap each helper with smolagents' `tool` decorator so that an LLM can
#     invoke it.  Each docstring **must** provide parameter descriptions in
#     order for smolagents to derive a JSON schema; hence the detailed
#     Google-style docstrings below.
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool  # noqa: E402


@_make_tool
def get_plan_ids_by_approval_tool(approval_type: str) -> List[int]:
    """Return IDs of plans whose *approval_type* matches the supplied text.

    Args:
        approval_type: Case-insensitive text such as "security_holders".

    Returns:
        A list of integer `plan_id` values whose `approval_type` exactly
        matches ``approval_type`` after normalisation.
    """
    return get_plan_ids_by_approval(approval_type)


@_make_tool
def get_plan_name_tool(plan_id: int) -> Optional[str]:
    """Return the human-readable `plan_name` for a given plan ID.

    Args:
        plan_id: Numeric identifier of the equity-compensation plan.

    Returns:
        The corresponding plan name if the ID exists, otherwise ``None``.
    """
    return get_plan_name(plan_id)


@_make_tool
def get_number_issued_tool(plan_id: int, fiscal_year: int) -> Optional[int]:
    """Return *column (a)* – securities issued – for a plan and fiscal year.

    Args:
        plan_id: Numeric ID of the target plan.
        fiscal_year: Four-digit fiscal year (e.g. ``2018``).

    Returns:
        Number of securities issued, or ``None`` if that metric is absent.
    """
    return get_number_issued(plan_id, fiscal_year)


@_make_tool
def get_number_remaining_tool(plan_id: int, fiscal_year: int) -> Optional[int]:
    """Return *column (c)* – securities remaining – for a plan and fiscal year.

    Args:
        plan_id: Numeric ID of the target plan.
        fiscal_year: Four-digit fiscal year (e.g. ``2018``).

    Returns:
        Number of securities still available for issuance, or ``None`` if
        not recorded.
    """
    return get_number_remaining(plan_id, fiscal_year)


@_make_tool
def list_metric_codes_tool(plan_id: int, fiscal_year: int) -> List[str]:
    """List all metric codes that exist for a plan in a given fiscal year.

    Args:
        plan_id: Numeric ID of the target plan.
        fiscal_year: Four-digit fiscal year whose metrics should be listed.

    Returns:
        A list of metric-code strings such as ``["NUM_ISSUED", "WAE_PRICE"]``.
    """
    return list_metric_codes(plan_id, fiscal_year)


@_make_tool
def compute_remaining_portion_tool(number_issued: int, number_remaining: int) -> str:
    """Compute percentage of remaining securities relative to the total.

    Args:
        number_issued: Securities already issued (column **a**).
        number_remaining: Securities still available (column **c**).

    Returns:
        A percentage string with one decimal place – e.g. ``"70.9%"``.
    """
    return compute_remaining_portion(number_issued, number_remaining)


# ---------------------------------------------------------------------------
# Decoy / supplementary tools (not required for the optimal reasoning path)
# ---------------------------------------------------------------------------

@_make_tool
def get_number_cancelled_tool(plan_id: int, fiscal_year: int) -> Optional[int]:
    """Return the number of cancelled grants for a plan and fiscal year.

    Args:
        plan_id: Numeric ID of the target plan.
        fiscal_year: Four-digit fiscal year.

    Returns:
        Count of cancelled securities, or ``None`` if not recorded.
    """
    return get_number_cancelled(plan_id, fiscal_year)


@_make_tool
def get_number_exercised_tool(plan_id: int, fiscal_year: int) -> Optional[int]:
    """Return the number of exercised securities for a plan and fiscal year.

    Args:
        plan_id: Numeric ID of the target plan.
        fiscal_year: Four-digit fiscal year.

    Returns:
        Count of exercised securities, or ``None`` if not recorded.
    """
    return get_number_exercised(plan_id, fiscal_year)


# ---------------------------------------------------------------------------
# 4️⃣  Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    get_plan_ids_by_approval_tool,
    get_plan_name_tool,
    get_number_issued_tool,
    get_number_remaining_tool,
    list_metric_codes_tool,
    compute_remaining_portion_tool,
    # Decoys
    get_number_cancelled_tool,
    get_number_exercised_tool,
]
