from __future__ import annotations
"""
tool_proxy.py
-------------
This thin proxy exposes to *agent_runner.py* the exact same list of
`smolagents`-compatible tool objects that are already defined inside
`agent.py`.

In normal circumstances we simply re-export `agent.TOOLS`, avoiding any
code duplication.  A small fallback block is included so that, in the very
unlikely event that importing `agent` fails (for example due to an
unexpected circular-import issue), the proxy will rebuild the wrappers on
its own – guaranteeing that `TOOLS` is always available.
"""

from typing import List

try:
    # Preferred path – reuse the wrappers created in agent.py
    from agent import TOOLS as _TOOLS  # noqa: F401

except Exception:  # pragma: no cover – fallback safety net
    # ------------------------------------------------------------------
    # Fallback: recreate the tool wrappers directly from tools_augmented.py
    # ------------------------------------------------------------------
    from smolagents.tools import tool as _make_tool
    from tools_augmented import (
        get_company_id,
        get_metric_id,
        get_financial_fact,
        subtract_numbers,
        round_to_decimals,
        list_available_companies,
        list_metrics_for_company,
        get_average_temperature,
        get_fuel_price,
    )

    @_make_tool
    def get_company_id_tool(company_name: str) -> int:
        """Return the internal numeric identifier for *company_name*."""
        return get_company_id(company_name)

    @_make_tool
    def get_metric_id_tool(metric_name: str) -> int:
        """Return the internal numeric identifier for *metric_name*."""
        return get_metric_id(metric_name)

    @_make_tool
    def get_financial_fact_tool(company_id: int, year: int, metric_id: int) -> float:
        """Fetch the stored value (in millions USD) for the given keys."""
        return get_financial_fact(company_id, year, metric_id)

    @_make_tool
    def subtract_numbers_tool(minuend: float, subtrahend: float) -> float:
        """Compute ``minuend - subtrahend``."""
        return subtract_numbers(minuend, subtrahend)

    @_make_tool
    def round_to_decimals_tool(value: float, decimals: int) -> float:
        """Round *value* to *decimals* decimal places."""
        return round_to_decimals(value, decimals)

    @_make_tool
    def list_available_companies_tool() -> List[str]:
        """List all company names present in the database."""
        return list_available_companies()

    @_make_tool
    def list_metrics_for_company_tool(company_id: int) -> List[str]:
        """List all metric names recorded for *company_id*."""
        return list_metrics_for_company(company_id)

    @_make_tool
    def get_average_temperature_tool(station_name: str, start_date: str, end_date: str) -> float:
        """Return mean temperature (°C) between *start_date* and *end_date*."""
        return get_average_temperature(station_name, start_date, end_date)

    @_make_tool
    def get_fuel_price_tool(fuel_name: str, date: str) -> float:
        """Return price of *fuel_name* on *date* (USD / unit)."""
        return get_fuel_price(fuel_name, date)

    _TOOLS = [
        get_company_id_tool,
        get_metric_id_tool,
        get_financial_fact_tool,
        subtract_numbers_tool,
        round_to_decimals_tool,
        list_available_companies_tool,
        list_metrics_for_company_tool,
        get_average_temperature_tool,
        get_fuel_price_tool,
    ]

# ------------------------------------------------------------------
# Public export expected by agent_runner.py
# ------------------------------------------------------------------
TOOLS = list(_TOOLS)  # type: ignore[name-defined]