from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper callables defined in ``tools_augmented.py`` as *smolagents*
Tool objects so that they can be used by ``agent_runner.py``.  Every wrapper
function MUST have a complete Google-style docstring because the
``smolagents`` JSON-schema generator is strict about documenting **all**
parameters.  The previous version failed for the two "distractor" tools whose
`year` argument lacked a description – this file fixes that issue.

In addition, we apply a tiny monkey-patch to ``ToolCallingAgent.run`` so that
its ``result.output`` member is *always* a plain string.  This prevents the
`agent_runner.py` helper (which blindly calls ``.strip()``) from crashing when
the underlying LLM chooses to return a bare number.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_settlement_events,
    get_available_component_types,
    list_components_of_event,
    get_principal_amount,
    sum_principal_by_jurisdiction,
    total_interest_by_year,  # distractor
    total_penalty_by_year,   # distractor
    get_jurisdictions,
)

###############################################################################
# Core task tools
###############################################################################


@_make_tool
def list_settlement_events_tool(year: int) -> List[Tuple[int, str, str]]:
    """Return every settlement event that occurred in *year*.

    Args:
        year: Four-digit fiscal year (e.g., ``2009``).

    Returns:
        A list of tuples ``(id, jurisdiction, description)`` ordered by the
        event identifier.
    """

    return list_settlement_events(year)


@_make_tool
def get_available_component_types_tool() -> List[str]:
    """List the different monetary component types stored in the database.

    Returns:
        A list such as ``["principal", "interest", "penalty"]``.
    """

    return get_available_component_types()


@_make_tool
def list_components_of_event_tool(settlement_id: int) -> List[Tuple[str, float]]:
    """Retrieve *all* monetary components for a settlement event.

    Args:
        settlement_id: Primary-key identifier obtained from
            :pyfunc:`list_settlement_events_tool`.

    Returns:
        A list of ``(component_type, amount_million)`` pairs.
    """

    return list_components_of_event(settlement_id)


@_make_tool
def get_principal_amount_tool(settlement_id: int) -> float:
    """Return only the **principal** component amount for a settlement.

    Args:
        settlement_id: Identifier of the settlement event.

    Returns:
        Principal amount (millions of USD).
    """

    return get_principal_amount(settlement_id)


@_make_tool
def sum_principal_by_jurisdiction_tool(year: int, jurisdiction: str) -> float:
    """Aggregate principal amounts for a given jurisdiction in a year.

    Args:
        year:         Fiscal year (e.g., ``2009``).
        jurisdiction: Jurisdiction name (case-insensitive), such as
            ``"federal"`` or ``"state"``.

    Returns:
        Sum of principal components (in millions).  Returns ``0.0`` if no
        matches exist.
    """

    return sum_principal_by_jurisdiction(year, jurisdiction)

###############################################################################
# Distractor / supplementary tools (still need full docstrings!)
###############################################################################


@_make_tool
def total_interest_by_year_tool(year: int) -> float:
    """Return the total *interest* components recorded for *year*.

    Args:
        year: Fiscal year whose interest components should be summed.

    Returns:
        Sum of interest components (in millions) for the specified year.
    """

    return total_interest_by_year(year)


@_make_tool
def total_penalty_by_year_tool(year: int) -> float:
    """Return the total *penalty* components recorded for *year*.

    Args:
        year: Fiscal year whose penalty components should be summed.

    Returns:
        Sum of penalty components (in millions) for the specified year.
    """

    return total_penalty_by_year(year)


@_make_tool
def get_jurisdictions_tool() -> List[str]:
    """Return the list of jurisdiction names present in the dataset.

    Returns:
        A list of jurisdiction strings (e.g., ``["federal", "state", "local"]``).
    """

    return get_jurisdictions()

###############################################################################
# Monkey-patch: make sure result.output is always a *string*
###############################################################################

try:
    from smolagents import ToolCallingAgent  # type: ignore
except Exception:  # pragma: no cover – smolagents guaranteed in eval environment
    ToolCallingAgent = None  # type: ignore

if ToolCallingAgent is not None:

    _orig_run = ToolCallingAgent.run  # save original implementation

    def _run_and_stringify(self, *args, **kwargs):  # type: ignore[override]
        """Wrapper around :pyfunc:`ToolCallingAgent.run` that coerces
        ``result.output`` into a plain *string* so that downstream code can call
        ``.strip()`` unconditionally.
        """

        result = _orig_run(self, *args, **kwargs)

        # Convert numerics (or any non-string) to string
        if not isinstance(result.output, str):
            if isinstance(result.output, (int, float)):
                result.output = str(int(round(result.output)))
            else:
                result.output = str(result.output)

        return result

    # Patch only once to avoid recursion on re-import
    if not getattr(ToolCallingAgent.run, "_stringify_patch", False):
        _run_and_stringify._stringify_patch = True  # type: ignore[attr-defined]
        ToolCallingAgent.run = _run_and_stringify  # type: ignore[assignment]

###############################################################################
# Public export consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    list_settlement_events_tool,
    get_available_component_types_tool,
    list_components_of_event_tool,
    get_principal_amount_tool,
    sum_principal_by_jurisdiction_tool,
    total_interest_by_year_tool,  # distractor
    total_penalty_by_year_tool,   # distractor
    get_jurisdictions_tool,
]
