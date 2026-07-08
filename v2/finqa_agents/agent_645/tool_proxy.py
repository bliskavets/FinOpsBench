from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose every helper function implemented in ``tools_augmented.py`` as a
*smolagents*-compatible tool so that ``agent_runner.py`` can import the
``TOOLS`` list and pass it straight to a ``ToolCallingAgent``.

The wrapper pattern mirrors the positive example provided in the task
instructions:  every underlying helper is re-exported via a thin function
whose sole purpose is to attach the ``@_make_tool`` decorator (required by
*smolagents*).  We purposefully replicate all public helpers – both the core
primitives needed to solve the exercise *and* the distractor utilities – so
that the available toolset is identical to the one advertised in the system
prompt.
"""

from typing import Dict, List, Union

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_contract_types,
    lookup_contract_id,
    list_metrics_for_contract,
    fetch_balance,
    get_balances_across_years,
    calculate_average,
    get_fair_value_level,
    list_valuation_techniques,
)

###############################################################################
# Core primitives                                                             #
###############################################################################


@_make_tool
def list_contract_types_tool() -> List[str]:
    """Return all derivative contract names available in the database.

    Returns:
        List[str]: A list containing the human-readable names of every
            derivative contract (e.g., ``"interest rate swaps"``).
    """

    return list_contract_types()


@_make_tool
def lookup_contract_id_tool(contract_name: str) -> int:  # noqa: D401
    """Look up the internal identifier (primary key) for a contract.

    Args:
        contract_name (str): The exact, human-readable name of the derivative
            contract whose ID should be retrieved – e.g., ``"interest rate swaps"``.

    Returns:
        int: The numeric primary-key ID corresponding to *contract_name*.
    """

    return lookup_contract_id(contract_name)


@_make_tool
def list_metrics_for_contract_tool(contract_name: str) -> List[str]:
    """List the distinct metrics recorded for a given contract.

    Args:
        contract_name (str): Human-readable contract name for which the metric
            list is requested.

    Returns:
        List[str]: Metric identifiers such as ``"aocl"`` or ``"net_income_effect"``.
    """

    return list_metrics_for_contract(contract_name)


@_make_tool
def fetch_balance_tool(contract_name: str, year: int, metric: str = "aocl") -> int:  # noqa: D401
    """Retrieve a single numeric balance (in thousands) from the database.

    Args:
        contract_name (str): The derivative contract, e.g., ``"interest rate swaps"``.
        year (int): Fiscal year for which the balance is requested (e.g., ``2009``).
        metric (str, optional): Metric to query.  Defaults to ``"aocl"`` (Accumulated
            Other Comprehensive Loss).

    Returns:
        int: The requested balance expressed in *thousands* of dollars.
    """

    return fetch_balance(contract_name, year, metric)


@_make_tool
def get_balances_across_years_tool(contract_name: str, metric: str = "aocl") -> Dict[int, int]:
    """Return balances for *all* years of a given contract & metric.

    Args:
        contract_name (str): The derivative contract name.
        metric (str, optional): Metric identifier (default ``"aocl"``).

    Returns:
        Dict[int, int]: Mapping from *year* → *balance* (in thousands).
    """

    return get_balances_across_years(contract_name, metric)


@_make_tool
def calculate_average_tool(numbers: List[Union[int, float]]) -> float:
    """Compute the arithmetic mean of the supplied numeric values.

    Args:
        numbers (List[Union[int, float]]): A non-empty list of numeric inputs.

    Returns:
        float: The average (mean) of *numbers*.
    """

    return calculate_average(numbers)

###############################################################################
# Supplementary / distraction tools                                           #
###############################################################################


@_make_tool
def get_fair_value_level_tool(contract_name: str, year: int) -> int:  # noqa: D401
    """Return the fair-value hierarchy level (1/2/3) for a contract-year.

    Args:
        contract_name (str): Name of the contract, e.g., ``"interest rate swaps"``.
        year (int): Fiscal year of interest.

    Returns:
        int: The hierarchy level (1, 2 or 3).
    """

    return get_fair_value_level(contract_name, year)


@_make_tool
def list_valuation_techniques_tool() -> List[str]:
    """List the distinct valuation techniques referenced in the dataset.

    Returns:
        List[str]: Technique names such as ``"income approach"`` or ``"market approach"``.
    """

    return list_valuation_techniques()

###############################################################################
# Public export – the list consumed by ``agent_runner.py``                    #
###############################################################################

TOOLS = [
    # Core
    list_contract_types_tool,
    lookup_contract_id_tool,
    list_metrics_for_contract_tool,
    fetch_balance_tool,
    get_balances_across_years_tool,
    calculate_average_tool,
    # Distractions
    get_fair_value_level_tool,
    list_valuation_techniques_tool,
]
