from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
A thin wrapper that exposes every *public* helper in ``tools_augmented.py``
as a HuggingFace *smolagents* tool.  The agent_runner.py script simply
imports the list ``TOOLS`` defined here and hands it to the LLM agent.

Each real function is imported, wrapped with the ``@_make_tool`` decorator
and then collected in the list.  No additional logic is introduced – the
wrappers merely forward the call and preserve the original doc-strings so
that the LLM receives useful help text.
"""

import os
from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Ensure the synthetic database exists (helpful when the evaluation harness
# has not generated it yet).  If the DB already exists this is a cheap no-op.
# ---------------------------------------------------------------------------

from synthetic_db_generator_augmented import generate_augmented_db

db_file = "synthetic_finance.db"
if not os.path.exists(db_file):
    # Safely create the DB.  If another process creates it in the meantime
    # the generator will simply overwrite or succeed quietly.
    try:
        generate_augmented_db(db_file)
    except Exception:  # pragma: no cover – best-effort safeguard
        pass

# ---------------------------------------------------------------------------
# Import the *real* business-logic helpers that will do the heavy lifting.
# ---------------------------------------------------------------------------

from tools_augmented import (
    list_available_fiscal_years,
    get_fiscal_year_id,
    get_unrecognized_tax_benefit_balance,
    get_effective_tax_rate_impact,
    compute_percentage,
    # distraction helpers – still exposed so the LLM can see everything
    get_beginning_balance,
    get_other_financial_metric,
)

# ---------------------------------------------------------------------------
# Wrapper functions – one per underlying helper
# ---------------------------------------------------------------------------


@_make_tool
def list_available_fiscal_years_tool() -> List[int]:
    """Return all fiscal years available in the synthetic database.

    Returns:
        A list of integer years ordered ascending, e.g. ``[2014, 2015, …]``.
    """

    return list_available_fiscal_years()


@_make_tool
def get_fiscal_year_id_tool(year: int) -> int:
    """Translate a calendar *year* into the internal database identifier.

    Args:
        year: Calendar year such as ``2017``.
    Returns:
        Primary-key integer used internally by the database.
    """

    return get_fiscal_year_id(year)


@_make_tool
def get_unrecognized_tax_benefit_balance_tool(
    fiscal_year_id: int, balance_type: str = "ending"
) -> float:
    """Return a balance (in millions) of unrecognised tax benefits.

    Args:
        fiscal_year_id: Internal ID from ``get_fiscal_year_id_tool``.
        balance_type: Either ``"beginning"`` or ``"ending"`` (default).
    Returns:
        The requested balance in **millions** of USD.
    """

    return get_unrecognized_tax_benefit_balance(fiscal_year_id, balance_type)


@_make_tool
def get_effective_tax_rate_impact_tool(fiscal_year_id: int) -> float:
    """Amount of unrecognised tax benefits that would affect the tax rate.

    Args:
        fiscal_year_id: Internal fiscal-year identifier.
    Returns:
        Amount (millions of USD) that would affect the effective tax rate.
    """

    return get_effective_tax_rate_impact(fiscal_year_id)


@_make_tool
def compute_percentage_tool(part: float, whole: float, decimals: int = 1) -> float:
    """Compute ``part / whole × 100`` and round.

    Args:
        part: Numerator.
        whole: Denominator (must not be zero).
        decimals: Number of decimals places (default 1).
    Returns:
        Percentage value rounded to *decimals* decimal places.
    """

    return compute_percentage(part, whole, decimals)


# ---------------------------- distraction wrappers ---------------------------


@_make_tool
def get_beginning_balance_tool(year: int) -> float:
    """Return beginning balance of unrecognised tax benefits for *year*.

    Args:
        year: Calendar year.
    Returns:
        Beginning balance (millions of USD).
    """

    return get_beginning_balance(year)


@_make_tool
def get_other_financial_metric_tool(year: int, metric_name: str) -> float:
    """Return assorted *unrelated* financial metrics (pure noise).

    Args:
        year: Calendar year.
        metric_name: Name such as ``"cash_from_operations"``.
    Returns:
        Amount (millions of USD) for the given metric.
    """

    return get_other_financial_metric(year, metric_name)


# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_fiscal_years_tool,
    get_fiscal_year_id_tool,
    get_unrecognized_tax_benefit_balance_tool,
    get_effective_tax_rate_impact_tool,
    compute_percentage_tool,
    # distractions
    get_beginning_balance_tool,
    get_other_financial_metric_tool,
]
