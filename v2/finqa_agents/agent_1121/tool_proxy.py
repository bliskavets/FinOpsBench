from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the *tools* from ``tools_augmented.py`` in a format understood by the
HuggingFace *smolagents* framework.  Each public helper is wrapped with the
``@smolagents.tools.tool`` decorator so that a JSON schema can be generated
at runtime.  The decorated callables are collected into the ``TOOLS`` list,
which is what ``agent_runner.py`` imports when spinning-up the agent.
"""

from typing import List, Dict, Tuple, Optional

from tools_augmented import (
    list_sections,
    resolve_section_id,
    list_years_for_section,
    fetch_raw_maturity,
    convert_to_usd,
    calc_percentage_growth,
    fetch_average_maturity,
)

# ---------------------------------------------------------------------------
# Optional dependency handling – during some offline tests *smolagents* might
# not be installed.  In that case we silently fall back to a no-op decorator
# so that importing this file never crashes.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – makes local unit-tests easier

    def _make_tool(func):  # type: ignore
        """Fallback stub when *smolagents* is absent – simply returns *func*."""

        return func

# ---------------------------------------------------------------------------
# Thin wrappers around the real business-logic functions                      
# ---------------------------------------------------------------------------


@_make_tool
def list_sections_tool() -> List[str]:
    """Return the names of all statement sections stored in the database.

    Args:
    Returns:
        A list of section names ordered alphabetically.
    """

    return list_sections()


@_make_tool
def resolve_section_id_tool(section_name: str) -> Optional[int]:
    """Translate *section_name* (e.g., "Debt Maturities") to its numeric id.

    Args:
        section_name: Human-readable section label whose primary-key id is
            requested.

    Returns:
        The integer primary-key id if the section exists, otherwise ``None``.
    """

    return resolve_section_id(section_name)


@_make_tool
def list_years_for_section_tool(section_name: str) -> List[int]:
    """Return all fiscal years that have a maturity entry for *section_name*.

    Args:
        section_name: Name of the financial-statement section, for example
            "Debt Maturities".

    Returns:
        A list of four-digit fiscal years (e.g., ``[2008, 2009, 2010]``) that
        contain entries in the *maturity_schedule* table for the specified
        section.  The list is sorted in ascending order.  If the section does
        not exist, an empty list is returned.
    """

    return list_years_for_section(section_name)


@_make_tool
def fetch_raw_maturity_tool(section_name: str, year: int) -> Optional[Tuple[int, str]]:
    """Fetch the raw (amount, unit) pair for *section_name* in *year*.

    Args:
        section_name: Name of the financial-statement section.
        year: Four-digit fiscal year for which the maturity amount is needed.

    Returns:
        A tuple ``(amount, unit)``, such as ``(605762, "USD")``, or ``None``
        if no matching row exists.
    """

    return fetch_raw_maturity(section_name, year)


@_make_tool
def convert_to_usd_tool(amount: int, unit: str) -> Optional[int]:
    """Convert *amount* expressed in *unit* into plain U.S. dollars.

    Args:
        amount: Numeric amount as stored in the database.
        unit: Measurement unit string (e.g., ``"USD"`` or ``"USD_thousands"``).

    Returns:
        The amount scaled into dollars, or ``None`` if the unit is unknown.
    """

    return convert_to_usd(amount, unit)


@_make_tool
def calc_percentage_growth_tool(start_value: int, end_value: int) -> str:
    """Calculate the percentage growth from *start_value* to *end_value*.

    Args:
        start_value: Beginning amount in U.S. dollars.
        end_value:   Ending amount in U.S. dollars.

    Returns:
        Growth rate rounded to the nearest whole percent, expressed as a
        string with a trailing percent sign (e.g., ``"214%"``).
    """

    return calc_percentage_growth(start_value, end_value)


@_make_tool
def fetch_average_maturity_tool(section_name: str) -> Optional[float]:
    """Return the average raw maturity amount for the given *section_name*.

    Args:
        section_name: Name of the financial-statement section.

    Returns:
        The simple arithmetic mean of the raw ``amount`` column for the
        requested section (units *not* converted), or ``None`` if the section
        does not exist.
    """

    return fetch_average_maturity(section_name)


# ---------------------------------------------------------------------------
# Registry – this is what ``agent_runner.py`` imports.                       
# ---------------------------------------------------------------------------

TOOLS = [
    list_sections_tool,
    resolve_section_id_tool,
    list_years_for_section_tool,
    fetch_raw_maturity_tool,
    convert_to_usd_tool,
    calc_percentage_growth_tool,
    fetch_average_maturity_tool,
]
