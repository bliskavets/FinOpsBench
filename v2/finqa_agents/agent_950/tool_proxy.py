from __future__ import annotations

"""tool_proxy.py

This proxy file exposes **exactly** the same tool wrappers that are already
implemented (and fully documented) inside `agent.py`, but collects them in a
single list named `TOOLS` so that `agent_runner.py` can import and use them
without having to load the whole agent logic.

No additional logic is introduced here – we simply re-export the decorated
functions.  This guarantees that the behaviour, signatures and doc-strings
remain perfectly in sync with the canonical definitions used elsewhere in the
repo.
"""

# ---------------------------------------------------------------------------
# Import the decorated tool wrappers from agent.py ---------------------------
# ---------------------------------------------------------------------------

from agent import (
    list_company_names_tool,
    find_company_ids_by_keyword_tool,
    list_fiscal_years_for_company_tool,
    get_period_id_tool,
    list_activity_type_names_tool,
    get_activity_type_id_tool,
    get_shares_for_period_activity_tool,
    get_shares_tool,
    compute_ratio_tool,
    # Distraction / supplementary tools
    get_fair_value_tool,
    list_all_activity_records_tool,
)

# ---------------------------------------------------------------------------
# Public export --------------------------------------------------------------
# ---------------------------------------------------------------------------

TOOLS = [
    list_company_names_tool,
    find_company_ids_by_keyword_tool,
    list_fiscal_years_for_company_tool,
    get_period_id_tool,
    list_activity_type_names_tool,
    get_activity_type_id_tool,
    get_shares_for_period_activity_tool,
    get_shares_tool,
    compute_ratio_tool,
    # extra (not essential for the optimal plan)
    get_fair_value_tool,
    list_all_activity_records_tool,
]
