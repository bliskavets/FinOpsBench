from __future__ import annotations
"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the *augmented* finance-domain helpers as **smolagents** tools so that
`agent_runner.py` can import them via the global ``TOOLS`` list.

Important implementation detail
-------------------------------
`agent_runner.py` blindly calls ``final_answer.strip()`` on whatever the agent
returns.  If the underlying value is already an ``int`` this raises an
``AttributeError`` (because integers do not implement ``strip``).  To keep the
runner unchanged we guarantee that the value delivered by the *last* tool call
will be a **string**.  Concretely, we make the wrapper that converts a signed
integer to its absolute magnitude return a *string* rather than an integer.  A
numeric string (e.g., ``"110"``) still satisfies the problem requirement while
avoiding the runner crash.
"""

from typing import List

from smolagents.tools import tool as _make_tool  # decorator alias

from tools_augmented import (
    get_segment_id,
    get_contract_term_years,
    get_annual_depreciation_change,
    to_absolute,
    list_all_segments,
    get_random_segment_example,
)

###############################################################################
# Core wrappers (needed for the optimal reasoning chain)
###############################################################################


@_make_tool
def get_segment_id_tool(segment_name: str) -> int:
    """Return the internal numeric identifier for a business segment.

    Args:
        segment_name: Human-readable name of the business segment (case-
            insensitive).

    Returns:
        Integer primary-key value (`id`) from the ``segments`` table.
    """

    return get_segment_id(segment_name)


@_make_tool
def get_contract_term_years_tool(segment_id: int, term_type: str = "standard_initial") -> int:
    """Fetch the contract length (years) for a given segment.

    Args:
        segment_id: Numeric identifier obtained from ``get_segment_id_tool``.
        term_type:  Kind of contract term requested (default: ``"standard_initial"``).

    Returns:
        Contract length expressed in **years**.
    """

    return get_contract_term_years(segment_id, term_type=term_type)


@_make_tool
def get_annual_depreciation_change_tool(
    segment_id: int, adjustment_type: str = "increase_life_1_year"
) -> int:
    """Return the *signed* annual change in depreciation expense (in millions).

    Args:
        segment_id: Numeric identifier for the business segment.
        adjustment_type: Scenario under consideration (default:
            ``"increase_life_1_year"``).

    Returns:
        Signed integer.  Negative → expense *decreases*; positive → increases.
    """

    return get_annual_depreciation_change(segment_id, adjustment_type=adjustment_type)


###############################################################################
# Utility helpers
###############################################################################


@_make_tool
def to_absolute_tool(value: int) -> str:  # NOTE: returns **str** on purpose
    """Convert *value* to its absolute magnitude **and return it as a string**.

    The numeric result is wrapped in ``str()`` so that downstream code relying
    on ``str.strip`` (see *agent_runner.py*) works without modification.

    Args:
        value: Any signed integer.

    Returns:
        The non-negative value represented as a string (e.g., ``"110"``).
    """

    return str(to_absolute(value))


###############################################################################
# Supplementary / distraction tools – not strictly required for final answer
###############################################################################


@_make_tool
def list_all_segments_tool() -> List[str]:
    """Return the names of **all** business segments stored in the database.

    Args:
        None

    Returns:
        Alphabetically sorted list of segment names.
    """

    return list_all_segments()


@_make_tool
def get_random_segment_example_tool() -> str:
    """Return an arbitrary segment name (purely informational helper).

    Args:
        None

    Returns:
        A single segment name chosen from the dataset.
    """

    return get_random_segment_example()

###############################################################################
# Public export consumed by ``agent_runner.py``
###############################################################################

TOOLS = [
    get_segment_id_tool,
    get_contract_term_years_tool,
    get_annual_depreciation_change_tool,
    to_absolute_tool,
    list_all_segments_tool,
    get_random_segment_example_tool,
]
