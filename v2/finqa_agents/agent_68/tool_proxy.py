from __future__ import annotations

"""tool_proxy.py

Expose the augmented finance-domain helpers as *smolagents*-compatible tools.
The list `TOOLS` is imported by `agent_runner.py`.

Each wrapper MUST contain a docstring that enumerates **all** parameters so
that `smolagents` can automatically derive a JSON-Schema for the tool.  A
missing description for any parameter will raise a `DocstringParsingException`,
so be meticulous!  See https://github.com/huggingface/smol-agents for details.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
#  Low-level helpers implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_financial_items,
    resolve_item_alias,
    list_reporting_units,
    amount_millions,
    difference_millions,
    random_financial_fact,
)

# ---------------------------------------------------------------------------
#  Thin wrappers – convert pure Python helpers into "callable tools" for the
#  agent.  The @_make_tool decorator from *smolagents* inspects the docstring
#  to build a JSON schema, therefore the docstrings below follow the expected
#  format (Args / Returns).
# ---------------------------------------------------------------------------


@_make_tool
def list_financial_items_tool() -> List[str]:
    """Return all canonical balance-sheet / income-statement item names.

    Args:
    Returns:
        List[str]: Alphabetically-sorted canonical item names stored in the
        synthetic finance database.
    """

    return list_financial_items()


@_make_tool
def resolve_item_alias_tool(name_or_alias: str) -> str:
    """Resolve an alias (or exact name) to its canonical item name.

    Args:
        name_or_alias: Either a canonical item name *or* any registered alias
            (e.g. "Carrying Amount (Consolidated)").
    Returns:
        str: The canonical item name as stored in the database.
    """

    return resolve_item_alias(name_or_alias)


@_make_tool
def list_reporting_units_tool() -> List[str]:
    """List all reporting units present in the dataset.

    Args:
    Returns:
        List[str]: Sorted reporting-unit names such as
        "Citigroup – Consolidated", "Citigroup – EMEA", …
    """

    return list_reporting_units()


@_make_tool
def amount_millions_tool(item_name_or_alias: str, unit_name: str, fiscal_year: int) -> int:
    """Fetch an audited amount in *millions of USD* for a given item / unit / year.

    Args:
        item_name_or_alias: Canonical name **or** recognised alias of the item.
        unit_name: Exact reporting-unit name (e.g. "Citigroup – Consolidated").
        fiscal_year: Fiscal year as four-digit integer (e.g. 2008).
    Returns:
        int: Amount expressed in millions of USD.
    """

    return amount_millions(item_name_or_alias, unit_name, fiscal_year)


@_make_tool
def difference_millions_tool(later_year_value: int, earlier_year_value: int) -> int:
    """Compute a year-over-year difference in millions of USD.

    Args:
        later_year_value: The amount for the **later** year (e.g. 2008).
        earlier_year_value: The amount for the **earlier** year (e.g. 2007).
    Returns:
        int: Arithmetic difference calculated as
        ``later_year_value − earlier_year_value`` (may be negative).
    """

    return difference_millions(later_year_value, earlier_year_value)


@_make_tool
def random_financial_fact_tool() -> str:
    """Return a random (and usually irrelevant) financial fact.

    Args:
    Returns:
        str: Human-readable sentence describing a randomly selected fact from
        the database.  Provided mainly as a distraction for the agent.
    """

    return random_financial_fact()


# ---------------------------------------------------------------------------
#  Registry – this is what `agent_runner.py` imports.
# ---------------------------------------------------------------------------

TOOLS = [
    list_financial_items_tool,
    resolve_item_alias_tool,
    list_reporting_units_tool,
    amount_millions_tool,
    difference_millions_tool,
    random_financial_fact_tool,  # decoy
]
