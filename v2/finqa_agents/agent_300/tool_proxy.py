from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
This module exposes the *exact* set of tools that the LLM agent needs in order
to solve the debt–maturity-schedule question.  Each low-level helper living in
``tools_augmented.py`` is wrapped with the ``@_make_tool`` decorator from
*smolagents*, thereby turning the normal Python callables into Tool objects
that the agent can invoke through the JSON-based tool-calling interface.

The public symbol expected by ``agent_runner.py`` is the list named ``TOOLS``.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level DB helpers (imported from the synthetic tool set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_maturity_buckets,
    get_obligation_types_for_bucket,
    get_obligation_amount,
    get_summary_total,
    get_interest_rate,
    list_subsidiary_buckets,
)

# ---------------------------------------------------------------------------
# Wrap each helper with @_make_tool so the agent can call them.
# ---------------------------------------------------------------------------


@_make_tool
def list_maturity_buckets_tool() -> List[str]:
    """Return every maturity-bucket label in the company’s schedule.

    Args:
        None

    Returns:
        List[str]: Example – ["2011", "2012", "2013", "2014", "2015", "thereafter"].
    """

    return list_maturity_buckets()


@_make_tool
def get_obligation_types_for_bucket_tool(bucket_label: str) -> List[str]:
    """List the obligation types recorded for a specific maturity bucket.

    Args:
        bucket_label (str): Bucket label such as ``"2014"`` or ``"thereafter"``.

    Returns:
        List[str]: Obligation types present (e.g. ["principal", "interest", "fees"]).
    """

    return get_obligation_types_for_bucket(bucket_label)


@_make_tool
def get_obligation_amount_tool(bucket_label: str, obligation_type: str) -> Optional[int]:
    """Return the cash amount (in *thousands* of USD) for a given bucket/type.

    Args:
        bucket_label (str): The maturity bucket label (e.g. ``"2011"``).
        obligation_type (str): Obligation type (e.g. ``"principal"``).

    Returns:
        Optional[int]: Amount in thousands or ``None`` if not found.
    """

    return get_obligation_amount(bucket_label, obligation_type)


@_make_tool
def get_summary_total_tool(obligation_type: str) -> Optional[int]:
    """Return the company-wide total for the specified obligation type.

    Args:
        obligation_type (str): Usually ``"principal"``.

    Returns:
        Optional[int]: Total amount in thousands or ``None`` if absent.
    """

    return get_summary_total(obligation_type)


# ---- Distraction / auxiliary tools ---------------------------------------


@_make_tool
def get_interest_rate_tool(year: int) -> Optional[float]:
    """Return the stored (irrelevant) interest rate for the given calendar year.

    Args:
        year (int): Calendar year (e.g. 2012).

    Returns:
        Optional[float]: Interest rate in percent, or ``None`` if not present.
    """

    return get_interest_rate(year)


@_make_tool
def list_subsidiary_buckets_tool() -> List[str]:
    """List bucket labels belonging to an unrelated subsidiary schedule.

    Args:
        None

    Returns:
        List[str]: Bucket labels from the subsidiary dataset (pure distraction).
    """

    return list_subsidiary_buckets()


# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_maturity_buckets_tool,
    get_obligation_types_for_bucket_tool,
    get_obligation_amount_tool,
    get_summary_total_tool,
    get_interest_rate_tool,         # distraction
    list_subsidiary_buckets_tool,   # distraction
]
