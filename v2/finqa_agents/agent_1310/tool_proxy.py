"""tool_proxy.py

Expose the collection of smol-agents *Tool* objects so that
`agent_runner.py` can import them via the global ``TOOLS`` variable.

Rather than re-implementing the individual wrappers, we simply re-export
those that have already been defined – and decorated – in *agent.py*.
This guarantees that:
    • The exact same callable objects are used consistently across the
      code-base.
    • Any change to the underlying tool definitions only needs to happen
      in one place (*agent.py*).
"""
from __future__ import annotations

# Import the already-decorated Tool objects from *agent.py*
from agent import (
    get_starting_asbestos_cases_tool,
    get_asbestos_adjustments_tool,
    get_asbestos_new_cases_tool,
    get_asbestos_resolved_cases_tool,
    calculate_pending_asbestos_cases_tool,
    compare_pending_cases_tool,
    compute_percentage_change_tool,
    get_total_settlement_amount_tool,
    get_economic_indicator_tool,
)

# ---------------------------------------------------------------------------
# Public export expected by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    get_starting_asbestos_cases_tool,
    get_asbestos_adjustments_tool,
    get_asbestos_new_cases_tool,
    get_asbestos_resolved_cases_tool,
    calculate_pending_asbestos_cases_tool,
    compare_pending_cases_tool,
    compute_percentage_change_tool,
    # Distraction / flavour tools
    get_total_settlement_amount_tool,
    get_economic_indicator_tool,
]

__all__ = ["TOOLS"]
