from __future__ import annotations

"""tool_proxy.py
Wrap the business-level helpers defined in `tools_augmented.py` with the
`@tool` decorator expected by **smolagents** so that an LLM agent can discover
and call them.  The wrapped callables are collected in the `TOOLS` list which
is what `agent_runner.py` imports.
"""

from typing import List

# ---------------------------------------------------------------------------
# 1️⃣  Try to import the real *smolagents* decorator.  When the library is not
#     available (e.g. during offline tests) fall back to a no-op substitute so
#     this module still imports cleanly.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – keep runtime functional without lib

    def _make_tool(fn):  # type: ignore  # noqa: D401
        """Fallback decorator that simply returns *fn* unchanged."""

        return fn

# ---------------------------------------------------------------------------
# 2️⃣  Import the underlying helper functions (all side-effect free).
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402  pylint: disable=wrong-import-position
    get_period_id,
    get_lease_commitment,
    list_all_period_labels,
    search_periods,
    get_random_guarantee_total,
)

# ---------------------------------------------------------------------------
# 3️⃣  Wrap every helper with @_make_tool providing full Google-style docstrings
#     so that *smolagents* can build JSON schemas without errors.
# ---------------------------------------------------------------------------


@_make_tool
def get_period_id_tool(label: str) -> int:
    """Return the unique numeric identifier for a fiscal-period label.

    Args:
        label: The exact period label, e.g. "fiscal 2021" or
            "total noncancelable future lease commitments".

    Returns:
        The integer *id* that represents **label** inside the SQLite database.
    """

    return get_period_id(label)


@_make_tool
def get_lease_commitment_tool(period_id: int, commitment_type: str) -> float:
    """Retrieve a lease-commitment amount (in millions of USD).

    Args:
        period_id: Internal id of the fiscal period (typically obtained via
            `get_period_id_tool`).
        commitment_type: Either "operating" or "capital" – determines which
            lease amount to fetch.

    Returns:
        The requested lease-commitment figure expressed in *millions* of
        dollars.
    """

    return get_lease_commitment(period_id, commitment_type)


@_make_tool
def list_all_period_labels_tool() -> List[str]:
    """List every fiscal-period label contained in the database.

    Returns:
        A chronologically ordered list of period labels (plain strings).
    """

    return list_all_period_labels()


@_make_tool
def search_periods_tool(keyword: str) -> List[str]:
    """Search fiscal-period labels that contain *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to search for inside period labels.  The comparison
            is performed case-insensitively.

    Returns:
        A chronologically ordered list of matching period labels.  The list
        may be empty when no match is found.
    """

    return search_periods(keyword)


@_make_tool
def get_random_guarantee_total_tool() -> float:
    """Distractor utility – total amount of all guarantee commitments.

    Returns:
        The aggregate guarantee commitments across *all* periods, expressed in
        millions of U.S. dollars.  This value is **not** required to solve the
        lease-percentage question but is exposed to increase the tool surface.
    """

    return get_random_guarantee_total()


# ---------------------------------------------------------------------------
# 4️⃣  Aggregate all wrapped tools for easy import by `agent_runner.py`.
# ---------------------------------------------------------------------------
TOOLS = [
    get_period_id_tool,
    get_lease_commitment_tool,
    list_all_period_labels_tool,
    search_periods_tool,
    get_random_guarantee_total_tool,
]

__all__ = ["TOOLS"]