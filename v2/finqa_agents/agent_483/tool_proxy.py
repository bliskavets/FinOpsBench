from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Proxy layer that converts the *raw* helper functions defined in
``tools_augmented.py`` into *smolagents*-compatible tools.  Each public
function is decorated with ``@smolagents.tools.tool`` which (among other
things) introspects the docstring to build an OpenAI-functions JSON schema.
For that reason every docstring **must** contain explicit descriptions for
all parameters and the return value.

The aggregated list of decorated callables is exposed via the module-level
constant ``TOOLS`` which is imported by ``agent_runner.py``.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    find_year_id,
    find_scenario_type_id,
    fetch_impact_musd,
    compute_ratio,
    list_all_scenario_types,
    fetch_fx_impact_example,
)

###############################################################################
#                               Core tools                                    #
###############################################################################


@_make_tool
def find_year_id_tool(calendar_year: int) -> int:  # noqa: D401
    """Return the internal surrogate key (``year_id``) for a calendar year.

    Args:
        calendar_year: Four-digit calendar year (e.g. ``2018``).

    Returns:
        The integer primary-key representing the supplied calendar year in the
        ``years`` dimension table.
    """

    return find_year_id(calendar_year)


@_make_tool
def find_scenario_type_id_tool(driver: str, magnitude_pct: int, direction: str) -> int:  # noqa: D401
    """Look up the identifier for a specific risk scenario.

    Args:
        driver: Risk driver such as ``"interest_rate"`` or ``"fx"``.
        magnitude_pct: Magnitude of the shock expressed as a percentage
            (e.g. ``10`` for a 10 % move).
        direction: Direction of the shock (e.g. ``"increase"``,
            ``"decrease"``, ``"strengthen"``).

    Returns:
        ``scenario_type_id`` that uniquely identifies the requested scenario.
    """

    return find_scenario_type_id(driver, magnitude_pct, direction)


@_make_tool
def fetch_impact_musd_tool(year_id: int, scenario_type_id: int) -> float:  # noqa: D401
    """Retrieve the recorded fair-value impact for a (year, scenario) pair.

    Args:
        year_id: Surrogate key obtained from :pyfunc:`find_year_id_tool`.
        scenario_type_id: Surrogate key obtained from
            :pyfunc:`find_scenario_type_id_tool`.

    Returns:
        Impact on the fair-market value of debt expressed in **millions of
        USD**.
    """

    return fetch_impact_musd(year_id, scenario_type_id)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float, precision: int = 1) -> float:  # noqa: D401
    """Compute and round the ratio *numerator ÷ denominator*.

    Args:
        numerator: Value to place in the numerator of the fraction.
        denominator: Value to place in the denominator of the fraction.
        precision: Number of decimal places to round the result to
            (default ``1``).

    Returns:
        The rounded ratio as a ``float``.
    """

    return compute_ratio(numerator, denominator, precision)

###############################################################################
#                        Supplementary / exploratory tools                    #
###############################################################################


@_make_tool
def list_all_scenario_types_tool() -> List[Dict[str, str]]:  # noqa: D401
    """List metadata for every scenario type stored in the database.

    Args:
        None

    Returns:
        A list of dictionaries where each dictionary contains the keys
        ``driver``, ``magnitude_pct`` and ``direction``.
    """

    return list_all_scenario_types()


@_make_tool
def fetch_fx_impact_example_tool(year: int, direction: str = "strengthen") -> float:  # noqa: D401
    """Return a *decoy* FX-impact value for demonstration purposes.

    Args:
        year: Four-digit calendar year (e.g. ``2018``).
        direction: Direction of the FX move – either ``"strengthen"`` or
            ``"weaken"`` (defaults to ``"strengthen"``).

    Returns:
        A synthetic impact figure (millions of USD) unrelated to the core task.
    """

    return fetch_fx_impact_example(year, direction)

###############################################################################
#                              Tool registry                                  #
###############################################################################

TOOLS = [
    # Essential tools
    find_year_id_tool,
    find_scenario_type_id_tool,
    fetch_impact_musd_tool,
    compute_ratio_tool,
    # Exploratory / decoy tools
    list_all_scenario_types_tool,
    fetch_fx_impact_example_tool,
]
