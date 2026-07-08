"""tool_proxy.py
=================
Expose the exact same tool objects (already wrapped with the
@smolagents.tools.tool decorator in *agent.py*) so that external code –
notably *agent_runner.py* – can import a single list named ``TOOLS`` and
pass it straight to a ``ToolCallingAgent``.

We simply re-export the decorated callables from *agent.py* and aggregate
them into the required list.  No new logic is introduced here; this file
is only an adapter / proxy layer.
"""
from __future__ import annotations

# ---------------------------------------------------------------------------
# Import the decorated tool callables from the existing *agent.py* module
# ---------------------------------------------------------------------------
from agent import (
    find_note_id_by_exact_name_tool,
    get_coupon_rate_percent_tool,
    get_principal_balance_million_tool,
    compute_annual_interest_expense_tool,
    list_issuer_notes_tool,
    get_issuer_average_coupon_tool,
    sample_random_note_names_tool,
)

# ---------------------------------------------------------------------------
# Public list that *agent_runner.py* expects
# ---------------------------------------------------------------------------
TOOLS = [
    find_note_id_by_exact_name_tool,
    get_coupon_rate_percent_tool,
    get_principal_balance_million_tool,
    compute_annual_interest_expense_tool,
    list_issuer_notes_tool,
    get_issuer_average_coupon_tool,
    sample_random_note_names_tool,
]
