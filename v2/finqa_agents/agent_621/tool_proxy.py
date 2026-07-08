from __future__ import annotations

"""tool_proxy.py – exposes the same tool objects that are wrapped in agent.py
so that *agent_runner.py* can import them via the TOOLS variable.

We simply re-export the already-decorated tool callables defined in agent.py.
Each object in the list is a `smolagents.tools.Tool` instance produced by the
`@_make_tool` decorator, perfectly suitable for the ToolCallingAgent that the
runner constructs.
"""

# Import the tool wrappers that were already created in agent.py
from agent import (
    list_lease_types_tool,
    list_year_buckets_for_lease_type_tool,
    get_lease_payment_tool,
    get_asset_allocation_percentage_tool,
    get_total_lease_payments_tool,
    summarise_lease_payments_tool,
    convert_millions_to_dollars_tool,
    list_supported_currencies_tool,
    convert_usd_to_currency_tool,
)

# ---------------------------------------------------------------------------
# Public list that agent_runner.py expects
# ---------------------------------------------------------------------------

TOOLS = [
    list_lease_types_tool,
    list_year_buckets_for_lease_type_tool,
    get_lease_payment_tool,
    get_asset_allocation_percentage_tool,
    get_total_lease_payments_tool,
    summarise_lease_payments_tool,
    convert_millions_to_dollars_tool,
    list_supported_currencies_tool,
    convert_usd_to_currency_tool,
]
