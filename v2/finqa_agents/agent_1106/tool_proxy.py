from __future__ import annotations
"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions implemented in ``tools_augmented.py`` as
smolagents-compatible *tools* **and** add a tiny run-time patch that guarantees
that the value returned by ``ToolCallingAgent.run`` is *always* a string.

Why the patch?
--------------
`agent_runner.py` (shipped by the user) assumes that whatever object comes back
from ``agent.run(prompt)`` has an ``output`` attribute whose *type* supports
``str.strip()``.  If the language model decides to answer with a bare integer
(e.g. ``467``) smolagents will deserialise that JSON token into a Python
``int``.  Built-in ``int`` obviously has no ``strip`` method, which leads to

    AttributeError: 'int' object has no attribute 'strip'

To stay within the constraints (we **cannot** edit ``agent_runner.py``) we
monkey-patch ``ToolCallingAgent.run`` during import so that, just before the
result object is returned to the caller, we cast ``result.output`` to
``str``.  This keeps the runner happy regardless of what the model outputs.

Apart from that safeguard, the module simply wraps the domain helpers with
``@_make_tool`` decorators and exposes them through the ``TOOLS`` list that
`agent_runner.py` imports.
"""

from typing import List, Dict, Any

from smolagents.tools import tool as _make_tool
from smolagents import ToolCallingAgent as _ToolCallingAgent  # for the patch

# ---------------------------------------------------------------------------
# Run-time patch – make sure result.output is *stringified*
# ---------------------------------------------------------------------------

_original_run = _ToolCallingAgent.run  # keep a reference to the genuine method


def _run_with_stringified_output(self: _ToolCallingAgent, *args: Any, **kwargs: Any):  # type: ignore[override]
    """Wrapper around the original ``run`` that coerces ``result.output`` to str."""

    result = _original_run(self, *args, **kwargs)

    # Coerce – but only if the attribute exists (defensive programming).
    if hasattr(result, "output"):
        result.output = str(result.output)
    return result


# Patch only once to avoid recursion if this module gets re-imported.
if not getattr(_ToolCallingAgent.run, "_stringify_patch_applied", False):
    _ToolCallingAgent.run = _run_with_stringified_output  # type: ignore[assignment]
    _ToolCallingAgent.run._stringify_patch_applied = True  # type: ignore[attr-defined]

# ---------------------------------------------------------------------------
# Business-logic helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_share_types,
    get_share_type_description,
    list_snapshot_dates_for_type,
    get_last_snapshot_in_year,
    get_share_count_on_date,
    summarize_grant_activity,
    get_quarterly_average_shares,
)

###############################################################################
# Tool wrappers – thin veneers that add rich docstrings for smolagents parsing
###############################################################################


@_make_tool
def list_available_share_types_tool() -> List[str]:
    """Return every share-type *code* present in the database.

    Returns:
        list[str]: For example ``["NIPU", "RSU", "DSU", "ESPP"]``.
    """

    return list_available_share_types()


@_make_tool
def get_share_type_description_tool(code: str) -> str:
    """Retrieve the human-readable description for a share type.

    Args:
        code: The share-type *code*, e.g. ``"NIPU"``.

    Returns:
        str: Textual description such as ``"Non-vested incentive/performance unit shares"``.
    """

    return get_share_type_description(code)


@_make_tool
def list_snapshot_dates_for_type_tool(code: str, ascending: bool = True) -> List[str]:
    """List all snapshot (report) dates stored for a share type.

    Args:
        code: Share-type code (e.g. ``"NIPU"``).
        ascending: ``True`` for chronological order, ``False`` for reverse chronological order.

    Returns:
        list[str]: Sequence of ISO dates in the form ``YYYY-MM-DD``.
    """

    return list_snapshot_dates_for_type(code, ascending=ascending)


@_make_tool
def get_last_snapshot_in_year_tool(code: str, year: int) -> str:
    """Return the *latest* snapshot date for ``code`` in ``year``.

    Args:
        code: Share-type code.
        year: Four-digit fiscal year (e.g. ``2011``).

    Returns:
        str: ISO date (``YYYY-MM-DD``) of the last snapshot inside the year.
    """

    return get_last_snapshot_in_year(code, year)


@_make_tool
def get_share_count_on_date_tool(code: str, report_date: str) -> int:
    """Return the share count (in *thousands*) on a specific report date.

    Args:
        code: Share-type code.
        report_date: ISO date (``YYYY-MM-DD``) corresponding to the snapshot.

    Returns:
        int: Number of shares outstanding *in thousands*.
    """

    return get_share_count_on_date(code, report_date)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not required for the optimal solution
# ---------------------------------------------------------------------------


@_make_tool
def summarize_grant_activity_tool(code: str, year: int) -> Dict[str, int]:
    """Summarise grant / vest / forfeit activity for a share type & year.

    Args:
        code: Share-type code.
        year: Four-digit fiscal year (e.g. ``2012``).

    Returns:
        Dict[str, int]: Keys ``granted``, ``vested`` and ``forfeited`` with integer values.
    """

    return summarize_grant_activity(code, year)


@_make_tool
def get_quarterly_average_shares_tool(code: str, year: int) -> float:
    """Compute the arithmetic average of quarter-end share counts.

    Args:
        code: Share-type code.
        year: Four-digit fiscal year.

    Returns:
        float: Average share count for the year (in thousands).
    """

    return get_quarterly_average_shares(code, year)


###############################################################################
# Public list that *agent_runner.py* expects
###############################################################################

TOOLS = [
    list_available_share_types_tool,
    get_share_type_description_tool,
    list_snapshot_dates_for_type_tool,
    get_last_snapshot_in_year_tool,
    get_share_count_on_date_tool,
    summarize_grant_activity_tool,
    get_quarterly_average_shares_tool,
]
