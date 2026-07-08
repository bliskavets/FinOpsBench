from __future__ import annotations

"""tool_proxy.py
=================
This module exposes an *identical* set of tools to those defined in
`tools_augmented.py`, but wraps each function with the
`@smolagents.tools.tool` decorator so that HuggingFace's *smolagents*
`ToolCallingAgent` can discover their signatures and invoke them.

Only thin wrappers are added; the business logic continues to live in
`tools_augmented.py`.
"""

from typing import Any, Dict, List

from smolagents.tools import tool as _make_tool  # type: ignore

# ---------------------------------------------------------------------------
# Import the underlying business‐logic functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_payment_buckets,
    bucket_label_to_id,
    get_sponsorship_payment,
    get_total_minimum_sponsorship_payments,
    # Distractor / supplementary helpers – not required for the optimal plan
    get_incentive_payment,
    list_all_contracts,
    get_total_incentive_sponsorship_payments,
)

# ---------------------------------------------------------------------------
# Thin wrappers with rich docstrings – required by *smolagents*
# ---------------------------------------------------------------------------


@_make_tool
def list_payment_buckets_tool() -> List[str]:
    """Return every time-bucket label stored in the database (e.g., "2017")."""

    return list_payment_buckets()


@_make_tool
def bucket_label_to_id_tool(bucket_label: str) -> int:
    """Translate a human-readable *bucket label* to its internal numeric ID.

    Args:
        bucket_label: Label such as "2018" or "2022 and thereafter".

    Returns:
        Integer primary-key corresponding to the supplied label.
    """

    return bucket_label_to_id(bucket_label)


@_make_tool
def get_sponsorship_payment_tool(
    bucket_id: int,
    payment_type: str = "minimum",
) -> int:
    """Return the sponsorship-payment amount for a bucket / payment-type pair.

    Args:
        bucket_id: Internal numeric identifier of the bucket.
        payment_type: Either "minimum" (default) or "incentive".

    Returns:
        Monetary amount in *thousands of U.S. dollars*.
    """

    return get_sponsorship_payment(bucket_id, payment_type)


@_make_tool
def get_total_minimum_sponsorship_payments_tool() -> int:
    """Return the grand total of *minimum* sponsorship payments (thousands USD)."""

    return get_total_minimum_sponsorship_payments()


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not necessary for solving the task
# ---------------------------------------------------------------------------


@_make_tool
def get_incentive_payment_tool(bucket_label: str) -> int:
    """Return the *incentive* payment amount (thousands USD) for the given label.

    Args:
        bucket_label: Human-readable bucket label (e.g., "2020").

    Returns:
        Incentive-type payment amount in thousands of U.S. dollars.
    """

    return get_incentive_payment(bucket_label)


@_make_tool
def list_all_contracts_tool() -> List[Dict[str, Any]]:  # noqa: D401
    """Return a list of all (fictional) endorsement contracts in the database."""

    return list_all_contracts()


@_make_tool
def get_total_incentive_sponsorship_payments_tool() -> int:
    """Return the grand total of *incentive* sponsorship payments (decoy)."""

    return get_total_incentive_sponsorship_payments()


# ---------------------------------------------------------------------------
# The list that *agent_runner.py* expects
# ---------------------------------------------------------------------------

TOOLS = [
    list_payment_buckets_tool,
    bucket_label_to_id_tool,
    get_sponsorship_payment_tool,
    get_total_minimum_sponsorship_payments_tool,
    # Distraction tools (still exposed to mirror tools_augmented.py)
    get_incentive_payment_tool,
    list_all_contracts_tool,
    get_total_incentive_sponsorship_payments_tool,
]
