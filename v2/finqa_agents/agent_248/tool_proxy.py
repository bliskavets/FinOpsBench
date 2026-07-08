from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Convert the **domain-specific helper functions** found in ``tools_augmented.py``
into *smolagents* Tool objects and expose them via the public ``TOOLS`` list so
that ``agent_runner.py`` can import and use them.

The *smolagents* helper ``@tool`` inspects a function’s type hints **and** its
Google-style docstring to construct the JSON schema that is sent to the LLM.
Consequently **every argument must be explicitly documented** in an ``Args:``
section of the docstring; otherwise a ``DocstringParsingException`` will be
raised.  The wrappers below therefore include complete docstrings for all
parameters and return values.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import raw business-logic helpers (the *real* work happens here)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_jurisdictions,
    get_total_period_label,
    get_period_id,
    get_nol_amount,
    add_numbers,
    # Distraction helpers – exposed as well
    get_tax_credit_amount,
    get_glossary_definition,
)

###############################################################################
#                         🚀  Wrapper functions                               #
###############################################################################


@_make_tool
def list_jurisdictions_tool() -> List[str]:
    """Return every jurisdiction full-name that exists in the database.

    Args:
        None
    Returns:
        List[str]: A list like ``["federal", "foreign", "local", "state"]``.
    """

    return list_jurisdictions()


@_make_tool
def get_total_period_label_tool() -> str:
    """Return the label that represents the grand-total (overall) period.

    Args:
        None
    Returns:
        str: Period label such as ``"total"``.
    """

    return get_total_period_label()


@_make_tool
def get_period_id_tool(label: str) -> int:
    """Translate a human-readable period *label* into its surrogate PK.

    Args:
        label (str): Period label like ``"2016-2020"`` or ``"total"``.
    Returns:
        int: The integer primary-key that identifies the period in the DB.
    """

    return get_period_id(label)


@_make_tool
def get_nol_amount_tool(period_id: int, jurisdiction_full_name: str) -> int:
    """Return the NOL amount (in thousands USD) for a given key combination.

    Args:
        period_id (int): Surrogate primary-key identifying the reporting period.
        jurisdiction_full_name (str): Jurisdiction name, e.g. ``"federal"``.

    Returns:
        int: Net operating loss amount for the specified (period, jurisdiction).
    """

    return get_nol_amount(period_id, jurisdiction_full_name)


@_make_tool
def add_numbers_tool(numbers: List[int]) -> int:
    """Calculate the arithmetic sum of a list of integers.

    Args:
        numbers (List[int]): Sequence of integers to be added together.
    Returns:
        int: The sum of all integers in *numbers*.
    """

    return add_numbers(numbers)

###############################################################################
#                 🪀  Supplementary / distraction tools                       #
###############################################################################


@_make_tool
def get_tax_credit_amount_tool(period_label: str, credit_type: str) -> int:
    """Return the tax-credit carry-forward amount for *period* and *credit type*.

    Args:
        period_label (str): Period label such as ``"2016-2020"``.
        credit_type (str): Credit type, e.g. ``"R&D"`` or ``"Foreign"``.
    Returns:
        int: Amount of the specified tax credit carry-forward.
    """

    return get_tax_credit_amount(period_label, credit_type)


@_make_tool
def get_glossary_definition_tool(term: str) -> str:
    """Return the glossary definition for *term*.

    Args:
        term (str): Glossary term, e.g. ``"NOL"``.
    Returns:
        str: Textual definition of the term.
    """

    return get_glossary_definition(term)


# ---------------------------------------------------------------------------
# Public export – list of all *Tool* objects that the agent may call
# ---------------------------------------------------------------------------
TOOLS = [
    list_jurisdictions_tool,
    get_total_period_label_tool,
    get_period_id_tool,
    get_nol_amount_tool,
    add_numbers_tool,
    # Decoy tools -----------------------------------------------------------
    get_tax_credit_amount_tool,
    get_glossary_definition_tool,
]
