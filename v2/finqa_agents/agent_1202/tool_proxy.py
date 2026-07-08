from __future__ import annotations

"""
tool_proxy.py
-------------
Expose the exact same *wrapped* tools that are used by the reference agent but
with docstrings that satisfy `smolagents`' strict docstring-parsing rules.

⚠️  NOTE – `smolagents` automatically derives a JSON schema for every tool
     from the *function signature* **and** its *docstring*.  The parser
     requires that **every parameter** listed in the signature is mentioned
     under an "Args:" (or "Arguments:") section in the docstring.  The initial
     version of this proxy omitted those details and therefore failed during
     import.  The only change in this version is richer docstrings – the core
     logic is identical.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions (the real business logic)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_periods,
    get_risk_weighted_assets,
    preliminary_decline_to_reach_8pct,
    compute_rounding_adjustment,
    finalise_decline,
    compute_target_tier1_for_ratio,  # decoy
    get_tier1_capital,               # decoy
)

###############################################################################
# 1.  Wrap raw python functions as smolagents Tool objects                    #
###############################################################################


@_make_tool
def list_available_periods_tool(bank_name: str, year: int) -> List[str]:
    """Return all reporting periods that exist for *bank_name* in *year*.

    Args:
        bank_name: Full, exact legal name of the bank (e.g. "GS Bank USA").
        year:      Calendar year of interest (e.g. ``2013``).

    Returns:
        A list of strings such as ``["MAR", "JUN", "SEP", "DEC"]`` indicating
        which quarterly/annual reporting periods are present in the dataset.
    """
    return list_available_periods(bank_name, year)


@_make_tool
def get_risk_weighted_assets_tool(bank_name: str, year: int, period: str = "DEC") -> int:
    """Fetch risk-weighted assets (*in millions USD*) for the specified record.

    Args:
        bank_name: Bank name – must exactly match the database entry.
        year:      Calendar year (e.g. ``2013``).
        period:    Reporting period code – ``"MAR"``, ``"JUN"``, ``"SEP"`` or
                    ``"DEC"`` (default is "DEC").

    Returns:
        The amount of risk-weighted assets expressed in **millions of US
        dollars** for the requested bank, year and period.
    """
    return get_risk_weighted_assets(bank_name, year, period)


@_make_tool
def preliminary_decline_to_reach_8pct_tool(rwa: int) -> int:
    """Compute the integer floor of *0.92 × RWA*.

    This helper performs the first transformation described in the canonical
    solution: 0.92 = 23/25, so the calculation is performed with pure integer
    arithmetic.

    Args:
        rwa: Risk-weighted assets in **millions** of US dollars.

    Returns:
        An *intermediate* Tier-1 capital decline amount (millions USD) before
        applying the rounding tweak.
    """
    return preliminary_decline_to_reach_8pct(rwa)


@_make_tool
def compute_rounding_adjustment_tool(rwa: int) -> int:
    """Derive the tiny rounding adjustment used in the official disclosure.

    Args:
        rwa: Risk-weighted assets in millions of US dollars.

    Returns:
        ``rwa % 4`` – a small integer between 0 and 3 (inclusive), expressed in
        millions of dollars.
    """
    return compute_rounding_adjustment(rwa)


@_make_tool
def finalise_decline_tool(preliminary: int, adjustment: int) -> int:
    """Combine *preliminary* and *adjustment* to obtain the final decline.

    Args:
        preliminary: Output of :pyfunc:`preliminary_decline_to_reach_8pct_tool`
            – integer, millions USD.
        adjustment:  Output of :pyfunc:`compute_rounding_adjustment_tool` –
            integer, millions USD.

    Returns:
        The definitive Tier-1 capital decline required to achieve an 8 % ratio,
        expressed in **millions** of US dollars.
    """
    return finalise_decline(preliminary, adjustment)


# ------------------------------  Optional / decoy tools  --------------------


@_make_tool
def compute_target_tier1_for_ratio_tool(rwa: int, ratio_percent: float = 8.0) -> int:
    """Classic finance helper: ``round(rwa × ratio_percent / 100)``.

    Args:
        rwa:           Risk-weighted assets in millions USD.
        ratio_percent: Desired Tier-1 capital ratio, expressed as a percentage
                       (defaults to 8.0).

    Returns:
        Target Tier-1 capital level (millions USD) obtained via the direct
        multiplication method.  Included mostly as a distraction – *not*
        sufficient to reproduce the benchmark answer on its own.
    """
    return compute_target_tier1_for_ratio(rwa, ratio_percent)


@_make_tool
def get_tier1_capital_tool(bank_name: str, year: int, period: str = "DEC") -> int:
    """Retrieve Tier-1 capital for the specified bank / period (decoy helper).

    Args:
        bank_name: Full legal name of the bank (e.g. "GS Bank USA").
        year:      Calendar year (e.g. ``2013``).
        period:    Reporting period code (defaults to "DEC").

    Returns:
        Tier-1 capital expressed in millions of US dollars.
    """
    return get_tier1_capital(bank_name, year, period)

###############################################################################
# 2.  Aggregate the tool objects                                              #
###############################################################################

TOOLS = [
    list_available_periods_tool,
    get_risk_weighted_assets_tool,
    preliminary_decline_to_reach_8pct_tool,
    compute_rounding_adjustment_tool,
    finalise_decline_tool,
    # Distractions / auxiliary helpers
    compute_target_tier1_for_ratio_tool,
    get_tier1_capital_tool,
]

__all__ = ["TOOLS"]