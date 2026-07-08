"""tool_proxy.py – thin re-export shim so that *agent_runner.py* can
load the already-defined, @_make_tool-decorated helpers that live in
*agent.py*.

Importing the wrappers from *agent.py* avoids duplication and guarantees
that the exact same Tool objects are surfaced to the runner.
"""
from __future__ import annotations

# All wrappers were created in *agent.py* with the proper @_make_tool decorator
# applied, therefore we simply re-export them here so that agent_runner.py can
# access a single, consolidated TOOLS list.

from agent import (
    list_fiscal_years_tool,
    list_property_categories_tool,
    list_relevant_property_categories_tool,
    list_countries_tool,
    get_square_feet_tool,
    sum_square_feet_for_country_tool,
    sum_square_feet_worldwide_tool,
    compute_percentage_tool,
)

# ---------------------------------------------------------------------------
# Public export expected by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_fiscal_years_tool,
    list_property_categories_tool,
    list_relevant_property_categories_tool,
    list_countries_tool,
    get_square_feet_tool,
    sum_square_feet_for_country_tool,
    sum_square_feet_worldwide_tool,
    compute_percentage_tool,
]
