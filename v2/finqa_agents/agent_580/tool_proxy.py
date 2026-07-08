from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Public *tool* wrappers that expose the helper functions contained in
``tools_augmented.py`` to the **smolagents** execution framework.

The ``agent_runner.py`` script simply performs:
    from tool_proxy import TOOLS

Therefore this module MUST:
    1.  Import the low-level helpers from ``tools_augmented.py``.
    2.  Wrap each one with the ``@tool`` decorator provided by
        ``smolagents`` so that a valid JSON schema is attached.
    3.  Export a list called ``TOOLS`` that contains all decorated callables.

No additional logic is introduced – every wrapper is a thin pass-through.
"""

from typing import Any, Dict, List, Tuple

from smolagents.tools import tool as _make_tool

import tools_augmented as _t

###############################################################################
# Core wrappers – one per helper in tools_augmented.py
###############################################################################


@_make_tool
def list_companies() -> List[Tuple[int, str]]:  # noqa: D401 – concise helper
    """Return all companies present in the synthetic database.

    Returns:
        A list of ``(company_id, company_name)`` tuples sorted alphabetically.
    """

    return _t.list_companies()


@_make_tool
def get_company_id_by_name(company_name: str) -> int:
    """Look up the unique *company_id* for a given company name.

    Args:
        company_name: Case-insensitive company name to search.

    Returns:
        The numeric identifier corresponding to *company_name*.
    """

    return _t.get_company_id_by_name(company_name)


@_make_tool
def list_divisions_for_company(company_id: int) -> List[Tuple[int, str]]:
    """List all divisions belonging to *company_id*.

    Args:
        company_id: Identifier returned by ``get_company_id_by_name``.

    Returns:
        A list of ``(division_id, division_name)`` tuples.
    """

    return _t.list_divisions_for_company(company_id)


@_make_tool
def list_programs_for_division(division_id: int, award_type: str | None = None) -> List[Tuple[int, str]]:
    """Return programmes that belong to a division.

    Args:
        division_id: Target division.
        award_type:  Optional filter such as ``"stock_options"``.

    Returns:
        A list of ``(program_id, program_name)`` tuples.
    """

    return _t.list_programs_for_division(division_id, award_type=award_type)


@_make_tool
def list_programs_for_company(company_id: int, award_type: str | None = None) -> List[Tuple[int, str, int]]:
    """Return programmes across the whole company.

    Args:
        company_id: Company identifier.
        award_type: Optional filter (e.g., ``"stock_options"``).

    Returns:
        A list of ``(program_id, program_name, division_id)`` tuples.
    """

    return _t.list_programs_for_company(company_id, award_type=award_type)


@_make_tool
def get_program_metadata(program_id: int) -> Dict[str, Any]:
    """Fetch metadata for a single programme.

    Args:
        program_id: Programme identifier.

    Returns:
        A dictionary with keys such as ``name``, ``award_type`` and
        ``division_id``.
    """

    return _t.get_program_metadata(program_id)


@_make_tool
def get_grant_years_for_program(program_id: int) -> List[int]:
    """Return fiscal years that have grant data for *program_id*.

    Args:
        program_id: Programme identifier.

    Returns:
        Sorted list of fiscal years (ints).
    """

    return _t.get_grant_years_for_program(program_id)


@_make_tool
def get_grants_awarded(program_id: int, fiscal_year: int) -> int:
    """Return number of grants awarded for a programme in a given year.

    Args:
        program_id: Programme identifier.
        fiscal_year: Fiscal year (e.g., 2014).

    Returns:
        Integer count of grants awarded.
    """

    return _t.get_grants_awarded(program_id, fiscal_year)


@_make_tool
def total_grants_for_company_year(company_id: int, fiscal_year: int, award_type: str | None = None) -> int:
    """Aggregate grants across *all* programmes for one company & year.

    Args:
        company_id: Company identifier.
        fiscal_year: Fiscal year of interest.
        award_type:  Optional award-type filter (e.g., ``"stock_options"``).

    Returns:
        Sum of grants; returns ``0`` if no matching rows exist.
    """

    return _t.total_grants_for_company_year(company_id, fiscal_year, award_type=award_type)


@_make_tool
def add_numbers(a: int, b: int) -> int:
    """Return the arithmetic sum of *a* and *b*.

    Args:
        a: First integer.
        b: Second integer.

    Returns:
        ``a + b``.
    """

    return _t.add_numbers(a, b)


@_make_tool
def sum_numbers(numbers: List[int]) -> int:
    """Return the sum of all integers in *numbers*.

    Args:
        numbers: List of integers to add.

    Returns:
        Sum of all values in *numbers* (``0`` for empty list).
    """

    return _t.sum_numbers(numbers)

###############################################################################
# Public export expected by ``agent_runner.py``
###############################################################################

TOOLS = [
    list_companies,
    get_company_id_by_name,
    list_divisions_for_company,
    list_programs_for_division,
    list_programs_for_company,
    get_program_metadata,
    get_grant_years_for_program,
    get_grants_awarded,
    total_grants_for_company_year,
    add_numbers,
    sum_numbers,
]
