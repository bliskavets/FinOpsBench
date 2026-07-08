from __future__ import annotations

"""Proxy module that exposes the toolbox functions to *smolagents*.

This file is imported by **agent_runner.py** which expects a global
variable ``TOOLS`` containing a list of callables that have been
annotated with the ``@smolagents.tools.tool`` decorator.  Instead of
re-implementing the wrappers here, we simply re-export the already
defined tool-wrapped functions from *agent.py*.
"""

# ---------------------------------------------------------------------------
# Third-party dependency (provided by the evaluation harness)
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool  # noqa: F401  # (imported for completeness)

# ---------------------------------------------------------------------------
# Import the tool-wrapped callables defined in *agent.py*
# ---------------------------------------------------------------------------
from agent import (  # noqa: F401
    search_accounts_tool,
    get_account_id_exact_tool,
    get_fiscal_year_id_tool,
    list_entry_types_tool,
    get_rollforward_amount_tool,
    get_percentage_change_tool,
    get_expense_amount_tool,
    list_all_accounts_tool,
)

# ---------------------------------------------------------------------------
# Public list of tools expected by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    search_accounts_tool,
    get_account_id_exact_tool,
    get_fiscal_year_id_tool,
    list_entry_types_tool,
    get_rollforward_amount_tool,
    get_percentage_change_tool,
    # – distractors –
    get_expense_amount_tool,
    list_all_accounts_tool,
]
