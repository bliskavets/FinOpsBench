"""tool_proxy.py
-------------------------------------------------------------------------
Expose the *tools_augmented.py* domain functions as smolagents-compatible
callables.  Each public function is wrapped with the ``@tool`` decorator so
that HuggingFace's *smolagents* library can discover its signature and
docstring and auto-generate the JSON schema required for function calling.

The *agent_runner.py* script simply does:
    from tool_proxy import TOOLS
so we must export a list named ``TOOLS`` that contains all these wrapped
functions.
"""
from __future__ import annotations

from typing import List, Tuple

# ---------------------------------------------------------------------------
# Import the official decorator.  If *smolagents* is not present (e.g. during
# static analysis) fall back to a harmless no-op so the file still imports.
# ---------------------------------------------------------------------------
try:
    from smolagents import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – allows import without the package

    def _make_tool(func=None, **_kwargs):  # type: ignore
        """Lightweight stand-in for ``smolagents.tool`` when the lib is absent."""

        def _decorator(f):  # noqa: D401 – keep signature identical
            return f

        # Support both @tool and @tool(...)
        if func is None:
            return _decorator
        return func

# ---------------------------------------------------------------------------
# Domain-specific logic imported from the underlying implementation layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_account_id,
    get_year_end_balance,
    compute_abs_difference,
    list_balances_for_account,
    describe_account,
    get_random_period_balance,
)

# ---------------------------------------------------------------------------
# Wrapped tool functions -----------------------------------------------------
# Each docstring MUST describe *all* parameters so that smolagents can build
# a JSON schema without raising ``DocstringParsingException``.
# ---------------------------------------------------------------------------


@_make_tool
def resolve_account_id_tool(account_name_or_alias: str) -> int:
    """Resolve a human-readable account name (or alias) to its canonical id.

    Args:
        account_name_or_alias: The exact account name appearing in the
            *accounts* table (e.g. "Allowance for Uncollectible Accounts") or a
            recognised alias such as "Bad Debt Reserve".

    Returns:
        The integer ``account_id`` used internally by the database.
    """

    return resolve_account_id(account_name_or_alias)


@_make_tool
def get_year_end_balance_tool(account_id: int, fiscal_year: int) -> float:
    """Return the December-31 (year-end) balance for the requested account.

    Args:
        account_id: Canonical account id obtained from
            ``resolve_account_id_tool``.
        fiscal_year: Four-digit fiscal year (e.g. ``2018``).

    Returns:
        The year-end balance as a signed float (negative for credit balances).
    """

    return get_year_end_balance(account_id, fiscal_year)


@_make_tool
def compute_abs_difference_tool(value1: float, value2: float) -> float:
    """Compute the absolute numeric difference between two values.

    Args:
        value1: The first numeric input.
        value2: The second numeric input.

    Returns:
        ``abs(value1 - value2)``⁠—always a non-negative float.
    """

    return compute_abs_difference(value1, value2)


@_make_tool
def list_balances_for_account_tool(
    account_id: int,
    start_year: int,
    end_year: int,
    include_interim: bool = False,
) -> List[Tuple[int, str, float]]:
    """List balances for an account over a range of fiscal years.

    Args:
        account_id: Canonical account id.
        start_year: First year in the range (inclusive).
        end_year: Last year in the range (inclusive).
        include_interim: If ``True`` return interim‐period balances (e.g.
            MAR31, JUN30) as well as year-end figures.

    Returns:
        A list of tuples ``(year, period_code, balance)`` sorted by year.
    """

    return list_balances_for_account(account_id, start_year, end_year, include_interim)


@_make_tool
def describe_account_tool(account_name_or_alias: str) -> str:
    """Provide a short plain-English explanation of the specified account.

    Args:
        account_name_or_alias: Account name or common alias.

    Returns:
        A human-readable description of the account’s financial meaning.
    """

    return describe_account(account_name_or_alias)


@_make_tool
def get_random_period_balance_tool(account_name_or_alias: str, fiscal_year: int) -> float:
    """Return a balance for a randomly chosen fiscal period (exploratory).

    Args:
        account_name_or_alias: Account name or alias whose balance you want to
            sample.
        fiscal_year: Four-digit fiscal year from which to draw the sample.

    Returns:
        A randomly selected balance (float) for the given year and account.
    """

    return get_random_period_balance(account_name_or_alias, fiscal_year)


# ---------------------------------------------------------------------------
# Public export consumed by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    resolve_account_id_tool,
    get_year_end_balance_tool,
    compute_abs_difference_tool,
    list_balances_for_account_tool,
    describe_account_tool,
    get_random_period_balance_tool,
]
