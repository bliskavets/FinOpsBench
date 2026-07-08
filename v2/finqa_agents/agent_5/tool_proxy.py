from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions defined in *tools_augmented.py*
so that they can be used by HuggingFace's *smolagents* library.

Each helper is wrapped with the ``@_make_tool`` decorator that turns a normal
Python function into a *Tool* object consumable by *smolagents*.  The
wrappers do **nothing** but forward the call while providing a docstring that
meets the JSON-schema extraction requirements of *smolagents* (i.e. every
argument and the return value are documented in an ``Args`` / ``Returns``
section).
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# The helper functions operate on an SQLite database that must exist before
# they are invoked.  The creator function is idempotent, so calling it at
# import-time is safe.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_database, DB_PATH  # noqa: E402

create_database(DB_PATH)

# ---------------------------------------------------------------------------
# Low-level helpers to expose
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402
    list_all_products,
    list_all_measures,
    get_product_id_by_exact_name,
    find_products_by_keyword,
    get_measure_id_by_exact_name,
    get_measure_value,
    compute_percentage_growth,
    get_measure_value_by_names,
)

###############################################################################
# Wrapper functions – ONLY docstrings have additional information
###############################################################################


@_make_tool
def list_all_products_tool() -> List[str]:
    """Return every product name present in the database.

    Args:
        None
    Returns:
        A list of product names sorted alphabetically.
    """

    return list_all_products()


@_make_tool
def list_all_measures_tool() -> List[str]:
    """Return the names of every financial measure available.

    Args:
        None
    Returns:
        A list of measure names sorted alphabetically (e.g., ``"fair_value"``).
    """

    return list_all_measures()


@_make_tool
def get_product_id_by_exact_name_tool(product_name: str) -> int:
    """Map an *exact* product name to its internal identifier.

    Args:
        product_name: Exact product name stored in the DB 
            (e.g., ``"loans_held_for_sale_locom"``).
    Returns:
        The integer ID corresponding to *product_name*.
    """

    return get_product_id_by_exact_name(product_name)


@_make_tool
def find_products_by_keyword_tool(keyword: str) -> List[str]:
    """Return product names that contain the supplied *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to search for inside product names.
    Returns:
        A list of matching product names sorted alphabetically.
    """

    return find_products_by_keyword(keyword)


@_make_tool
def get_measure_id_by_exact_name_tool(measure_name: str) -> int:
    """Resolve an exact measure name to its internal identifier.

    Args:
        measure_name: Exact measure name stored in the DB (e.g., ``"fair_value"``).
    Returns:
        The integer ID corresponding to *measure_name*.
    """

    return get_measure_id_by_exact_name(measure_name)


@_make_tool
def get_measure_value_tool(product_id: int, year: str, measure_id: int) -> float:
    """Retrieve the numeric value for a *(product, year, measure)* tuple.

    Args:
        product_id: Internal product identifier obtained from
            :pyfunc:`get_product_id_by_exact_name_tool`.
        year: Fiscal year expressed as a four-digit string (e.g., ``"2010"``).
        measure_id: Internal measure identifier obtained from
            :pyfunc:`get_measure_id_by_exact_name_tool`.
    Returns:
        The stored value (in **billions of USD**).
    """

    return get_measure_value(product_id, year, measure_id)


@_make_tool
def compute_percentage_growth_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage growth from *old_value* to *new_value*.

    Args:
        old_value: Starting numeric value (denominator).
        new_value: Ending numeric value (numerator).
    Returns:
        The growth rate expressed as a percentage (e.g., ``25.0`` means 25%).
    """

    return compute_percentage_growth(old_value, new_value)


@_make_tool
def get_measure_value_by_names_tool(product_name: str, year: str, measure_name: str) -> float:
    """Convenience wrapper that resolves *names* to IDs before fetching the value.

    Args:
        product_name: Exact product name.
        year: Fiscal year as a four-digit string.
        measure_name: Exact measure name (e.g., ``"fair_value"``).
    Returns:
        The requested value (in billions of USD).
    """

    return get_measure_value_by_names(product_name, year, measure_name)

###############################################################################
# Public list consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    list_all_products_tool,
    list_all_measures_tool,
    get_product_id_by_exact_name_tool,
    find_products_by_keyword_tool,
    get_measure_id_by_exact_name_tool,
    get_measure_value_tool,
    compute_percentage_growth_tool,
    get_measure_value_by_names_tool,
]
