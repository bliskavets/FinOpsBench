from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions from ``tools_augmented.py`` as *smolagents* tools
by decorating lightweight wrappers with ``@_make_tool``.

The *smolagents* library expects every parameter that appears in the Python
signature of a tool to be **documented in the docstring** (same for the return
value).  The original version of this file omitted the argument documentation
for a few wrappers which caused
``smolagents._function_type_hints_utils.DocstringParsingException`` at import
 time.  This revision adds complete *Args / Returns* sections to **all**
 wrappers so that a valid JSON schema can be generated.
"""

from typing import List

from smolagents.tools import tool as _make_tool

import tools_augmented as _t  # Underlying business-logic helpers

###############################################################################
# Core tools – required for solving the task                                  #
###############################################################################


@_make_tool
def get_reporting_period_id_tool(fiscal_year: int) -> int:
    """Return the *period_id* that corresponds to the provided fiscal year.

    Args:
        fiscal_year: Fiscal year of interest (e.g. ``2007``).

    Returns:
        Surrogate primary-key (``period_id``) used inside the synthetic DB.
    """

    return _t.get_reporting_period_id(fiscal_year)


@_make_tool
def list_metric_codes_tool(period_id: int) -> List[str]:
    """List **all** metric codes that are recorded for a reporting period.

    Args:
        period_id: Identifier obtained from :pyfunc:`get_reporting_period_id_tool`.

    Returns:
        A list of metric-code strings (e.g. ``["UNREALIZED_LOSS", "FX_GAIN", …]``).
    """

    return _t.list_metric_codes(period_id)


@_make_tool
def get_metric_after_tax_amount_tool(period_id: int, metric_code: str) -> float:
    """Retrieve the *after-tax* amount for a metric in a given period.

    Args:
        period_id: Reporting-period identifier.
        metric_code: Metric code string (e.g. ``"UNREALIZED_LOSS"``).

    Returns:
        Amount in **millions of USD** recorded *after* tax.
    """

    return _t.get_metric_after_tax_amount(period_id, metric_code)


@_make_tool
def get_metric_tax_effect_tool(period_id: int, metric_code: str) -> float:
    """Return the tax provision / benefit associated with a metric.

    Args:
        period_id: Reporting-period identifier.
        metric_code: Metric code string.

    Returns:
        Tax effect in millions of USD (positive = provision, negative = benefit).
    """

    return _t.get_metric_tax_effect(period_id, metric_code)


@_make_tool
def compute_pre_tax_amount_tool(after_tax_amount: float, tax_effect: float) -> float:
    """Convert an after-tax amount to its pre-tax equivalent.

    Pre-tax = *after-tax* + *tax effect*

    Args:
        after_tax_amount: Amount after tax (millions USD).
        tax_effect: Corresponding tax effect (millions USD).

    Returns:
        Pre-tax amount rounded to **one decimal place** (millions USD).
    """

    return _t.compute_pre_tax_amount(after_tax_amount, tax_effect)

###############################################################################
# Distractor / auxiliary tools (not needed for the optimal plan)              #
###############################################################################


@_make_tool
def get_fx_gain_after_tax_tool(period_id: int) -> float:
    """(Distractor) Return the after-tax foreign-exchange gain for a period.

    Args:
        period_id: Reporting-period identifier.

    Returns:
        After-tax FX gain (millions USD).
    """

    return _t.get_fx_gain_after_tax(period_id)


@_make_tool
def get_random_noise_metric_tool(period_id: int) -> float:
    """(Distractor) Return a random *noise* metric amount for a period.

    Args:
        period_id: Reporting-period identifier.

    Returns:
        An arbitrary financial metric amount (millions USD) **not** required for the answer.
    """

    return _t.get_random_noise_metric(period_id)

###############################################################################
# Public tool registry                                                        #
###############################################################################

TOOLS = [
    get_reporting_period_id_tool,
    list_metric_codes_tool,
    get_metric_after_tax_amount_tool,
    get_metric_tax_effect_tool,
    compute_pre_tax_amount_tool,
    # The following two tools are exposed for completeness but are not required
    # for the shortest reasoning path.
    get_fx_gain_after_tax_tool,
    get_random_noise_metric_tool,
]