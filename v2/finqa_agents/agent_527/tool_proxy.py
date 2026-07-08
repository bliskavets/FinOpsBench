from __future__ import annotations

"""tool_proxy.py
A *smolagents*-compatible proxy layer.

The real business logic lives in `tools_augmented.py` – here we merely expose
those helpers with the `@smolagents.tools.tool` decorator **and** provide
Google-style docstrings so that *smolagents* can generate valid JSON schemas
for each function (this is mandatory for the runtime to work).
"""

from typing import List, Union

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw helpers under private aliases so that the public names can be
# re-used for the decorated wrappers.  Nothing fancy – just avoiding a name
# clash.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_banks as _list_all_banks,
    fetch_bank_id as _fetch_bank_id,
    list_deposit_types as _list_deposit_types,
    fetch_deposit_type_id as _fetch_deposit_type_id,
    fetch_deposit_balance_million as _fetch_deposit_balance_million,
    calculate_percentage_change as _calculate_percentage_change,
    random_bank_sample as _random_bank_sample,
    average_balance_for_bank as _average_balance_for_bank,
)

###############################################################################
# Tool wrappers (names MUST match what the system-prompt advertises) ##########
###############################################################################


@_make_tool
def list_all_banks() -> List[str]:
    """Return every bank name stored in the synthetic database.

    Returns:
        List[str]: Alphabetically-sorted list of bank names.
    """

    return _list_all_banks()


@_make_tool
def fetch_bank_id(bank_name: str) -> int:  # noqa: D401 – imperative mood OK
    """Translate a bank name into its internal surrogate key.

    Args:
        bank_name (str): Exact name of the bank, e.g. "State Street Corporation".

    Returns:
        int: Numeric identifier for *bank_name*.
    """

    return _fetch_bank_id(bank_name)


@_make_tool
def list_deposit_types() -> List[str]:
    """List every deposit-type label present in the data-set.

    Returns:
        List[str]: Deposit-type names (e.g. "client deposits").
    """

    return _list_deposit_types()


@_make_tool
def fetch_deposit_type_id(deposit_type_name: str) -> int:
    """Map a deposit-type name to its internal identifier.

    Args:
        deposit_type_name (str): Deposit-type label, e.g. "client deposits".

    Returns:
        int: Surrogate key for *deposit_type_name*.
    """

    return _fetch_deposit_type_id(deposit_type_name)


@_make_tool
def fetch_deposit_balance_million(
    bank_id: int,
    deposit_type_id: int,
    year: int,
) -> int:
    """Return the year-end balance (in millions USD) for a composite key.

    Args:
        bank_id (int): Numeric id for the bank (see ``fetch_bank_id``).
        deposit_type_id (int): Numeric id for the deposit type (see ``fetch_deposit_type_id``).
        year (int): Calendar year (e.g. 2018).

    Returns:
        int: Balance expressed in *whole* millions of USD.
    """

    return _fetch_deposit_balance_million(bank_id, deposit_type_id, year)


@_make_tool
def calculate_percentage_change(new_value: Union[int, float], old_value: Union[int, float]) -> float:
    """Compute the percentage change from *old_value* → *new_value*.

    Args:
        new_value (Union[int, float]): The newer figure.
        old_value (Union[int, float]): The older / base figure.

    Returns:
        float: Percentage change rounded to one decimal place (e.g. ``2.0``).
    """

    return _calculate_percentage_change(new_value, old_value)


# ---------------------- Optional / exploration helpers ----------------------


@_make_tool
def random_bank_sample(k: int = 2) -> List[str]:
    """Return *k* random bank names (purely exploratory).

    Args:
        k (int, optional): Number of names to return. Defaults to ``2``.

    Returns:
        List[str]: Randomly-selected bank names.
    """

    return _random_bank_sample(k)


@_make_tool
def average_balance_for_bank(bank_id: int, start_year: int, end_year: int) -> float:
    """Average *total-deposits* balance for a bank between two years.

    Args:
        bank_id (int): Bank identifier.
        start_year (int): Inclusive start of the period.
        end_year (int): Inclusive end of the period.

    Returns:
        float: Average balance (in millions USD).
    """

    return _average_balance_for_bank(bank_id, start_year, end_year)


###############################################################################
# Public list consumed by `agent_runner.py` ###################################
###############################################################################

TOOLS = [
    list_all_banks,
    fetch_bank_id,
    list_deposit_types,
    fetch_deposit_type_id,
    fetch_deposit_balance_million,
    calculate_percentage_change,
    random_bank_sample,
    average_balance_for_bank,
]
