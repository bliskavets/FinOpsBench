from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions implemented in *tools_augmented.py* as
`smolagents`-compatible tools so that *agent_runner.py* can simply import the
`TOOLS` list.

The only pitfall we have to watch out for is the validation that
`smolagents` performs when it converts a Python callable into a JSON-schema
specification.  Each argument mentioned in the function signature **must** be
present in the docstring under an ``Args:`` section, otherwise an exception
(`DocstringParsingException`) is raised at import time.  Therefore we include
fully-specified Google-style docstrings for every wrapper below.
"""

###############################################################################
# Optional compatibility patch –  make sure `result.output` is always *str*  #
###############################################################################

from typing import Any, List, Tuple  # noqa: E402  – used after patch

try:
    from smolagents import ToolCallingAgent as _ToolCallingAgent  # type: ignore
except Exception:  # pragma: no cover – smolagents guaranteed in eval env
    _ToolCallingAgent = None  # type: ignore

if _ToolCallingAgent is not None:
    _orig_run = _ToolCallingAgent.run  # type: ignore[attr-defined]

    def _run_with_str_output(self, *args: Any, **kwargs: Any):  # type: ignore
        """Delegate to the original ``run`` but force ``result.output`` → str."""
        result = _orig_run(self, *args, **kwargs)  # type: ignore[misc]
        try:
            if hasattr(result, "output") and not isinstance(result.output, str):
                result.output = str(result.output)
        except Exception:  # pragma: no cover – never interfere with caller
            pass
        return result

    # Install the wrapper only once.
    if _ToolCallingAgent is not _run_with_str_output:  # type: ignore[comparison-overlap]
        _ToolCallingAgent.run = _run_with_str_output  # type: ignore[assignment]

###############################################################################
# Domain helpers – real implementation lives in `tools_augmented.py`          #
###############################################################################

from smolagents.tools import tool as _make_tool  # noqa: E402 (after patch)

from tools_augmented import (  # noqa: E402 – imported after smolagents patch
    list_all_currencies,
    get_currency_id,
    get_impact_for_currency_year,
    list_years_with_data_for_currency,
    get_yearly_total_impact,
    get_revenue_exposure_currencies,
    get_usd_fx_rate,
)

###############################################################################
# 🛠  Thin wrappers — add docstrings that satisfy smolagents' parser          #
###############################################################################


@_make_tool
def list_all_currencies_tool() -> List[Tuple[int, str, str]]:
    """Return the metadata for every currency stored in the warehouse.

    Args:
    Returns:
        A list of tuples ``(id, code, name)`` sorted alphabetically by
        currency code.
    """

    return list_all_currencies()


@_make_tool
def get_currency_id_tool(code: str) -> int:
    """Translate a 3-letter ISO currency *code* into its numeric identifier.

    Args:
        code: Three-letter ISO code such as ``"EUR"`` or ``"GBP"``.

    Returns:
        The integer primary-key ``id`` for the given currency in the DB.
    """

    return get_currency_id(code)


@_make_tool
def get_impact_for_currency_year_tool(code: str, year: int) -> int:
    """Fetch the *impact* figure (millions USD) for the specified pair.

    Args:
        code: Three-letter ISO currency code (e.g. ``"BRL"``).
        year: Fiscal year to query (e.g. ``2015``).

    Returns:
        Impact expressed in **millions of USD** for that currency/year.
    """

    return get_impact_for_currency_year(code, year)


@_make_tool
def list_years_with_data_for_currency_tool(code: str) -> List[int]:
    """List every fiscal year that has an impact entry for *code*.

    Args:
        code: Three-letter ISO currency code.

    Returns:
        Sorted list of years (``int``) that contain data for the currency.
    """

    return list_years_with_data_for_currency(code)


@_make_tool
def get_yearly_total_impact_tool(year: int) -> int:
    """Return the pre-aggregated *total impact* across **all** currencies.

    Args:
        year: Fiscal year for which the total is requested (e.g. ``2014``).

    Returns:
        Total impact (millions USD) for the specified year.
    """

    return get_yearly_total_impact(year)


@_make_tool
def get_revenue_exposure_currencies_tool() -> List[str]:
    """Return the canonical list of currency codes material to revenue exposure.

    Args:
    Returns:
        List of three-letter ISO codes (e.g. ``["BRL", "EUR", "GBP", "INR"]``)
        that must be included when computing the *total impact* KPI.
    """

    return get_revenue_exposure_currencies()


@_make_tool
def get_usd_fx_rate_tool(code: str, iso_date: str) -> float:
    """Retrieve the USD exchange rate for *code* on *iso_date*.

    Args:
        code: Three-letter ISO currency code (e.g. ``"JPY"``).
        iso_date: Calendar date in ISO-8601 format ``YYYY-MM-DD``.

    Returns:
        The USD exchange rate (float) retrieved from the DB.
    """

    return get_usd_fx_rate(code, iso_date)

###############################################################################
# Public constant expected by `agent_runner.py`                               #
###############################################################################

TOOLS = [
    list_all_currencies_tool,
    get_currency_id_tool,
    get_impact_for_currency_year_tool,
    list_years_with_data_for_currency_tool,
    get_yearly_total_impact_tool,
    get_revenue_exposure_currencies_tool,
    get_usd_fx_rate_tool,
]
