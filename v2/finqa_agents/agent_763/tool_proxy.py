from __future__ import annotations

"""tool_proxy.py – bridges *tools_augmented.py* with HuggingFace **smolagents**

The *agent_runner.py* script expects to `import TOOLS` from this module.  The
list below contains *smolagents*-compatible wrappers around the **public**
functions defined in `tools_augmented.py`.

Each wrapper:
    • simply forwards the call to the underlying helper in *tools_augmented.py*,
    • is decorated with `@smolagents.tools.tool` so that the library can turn
      it into a structured *Tool* object understood by the agent, and
    • includes doc-strings that follow the conventions required by smolagents
      (an "Args:" block that documents every parameter).
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_subsidiary_ids_excluding_country,
    filter_subsidiary_ids_by_currency,
    get_total_cash_for_subsidiaries_on,
    absolute_difference,
    get_total_domestic_cash_on,
    list_all_currency_codes,
)

###############################################################################
# ---------------------------  TOOL WRAPPERS  --------------------------------#
###############################################################################


@_make_tool
def list_subsidiary_ids_excluding_country_tool(exclude_country_code: str) -> List[int]:
    """Return IDs of subsidiaries whose *country_code* differs from the supplied one.

    Args:
        exclude_country_code: Two-letter ISO-3166 code that should be *excluded*
            (e.g. passing "US" yields all *foreign* subsidiaries).
    Returns:
        A list of integer subsidiary IDs that satisfy the filter condition.
    """

    return list_subsidiary_ids_excluding_country(exclude_country_code)


@_make_tool
def filter_subsidiary_ids_by_currency_tool(subsidiary_ids: List[int], currency_code: str) -> List[int]:
    """Filter a list of subsidiary IDs keeping only those whose cash is in a given currency.

    Args:
        subsidiary_ids: Candidate subsidiary IDs obtained from a previous step.
        currency_code: ISO currency code to retain (e.g. "USD").
    Returns:
        Filtered list containing only subsidiaries whose `cash_currency` equals
        the supplied `currency_code`.
    """

    return filter_subsidiary_ids_by_currency(subsidiary_ids, currency_code)


@_make_tool
def get_total_cash_for_subsidiaries_on_tool(subsidiary_ids: List[int], as_of_date: str) -> float:
    """Aggregate cash balances for the specified subsidiaries on a particular date.

    Args:
        subsidiary_ids: List of subsidiary IDs that should be aggregated.
        as_of_date: Date in ISO format (YYYY-MM-DD) for which the total is
            required.
    Returns:
        Total cash (in *billions* of USD) rounded to one decimal place.
    """

    return get_total_cash_for_subsidiaries_on(subsidiary_ids, as_of_date)


@_make_tool
def absolute_difference_tool(value_a: float, value_b: float) -> float:
    """Return the absolute difference between two numbers rounded to one decimal.

    Args:
        value_a: First numeric value.
        value_b: Second numeric value.
    Returns:
        Absolute value of (value_a - value_b) rounded to one decimal place.
    """

    return absolute_difference(value_a, value_b)


###############################################################################
# ----------------------  OPTIONAL / EXTRA TOOLS  ---------------------------#
# These are *not* needed for the optimal solution but are exposed for          #
# completeness so that an agent can explore alternate reasoning paths.        #
###############################################################################


@_make_tool
def get_total_domestic_cash_on_tool(as_of_date: str) -> float:
    """Return the total cash held by *domestic* (US) subsidiaries on a given date.

    Args:
        as_of_date: Date in ISO format (YYYY-MM-DD).
    Returns:
        Aggregated cash balance (in billions of USD) for domestic subsidiaries
        on the specified date.
    """

    return get_total_domestic_cash_on(as_of_date)


@_make_tool
def list_all_currency_codes_tool() -> List[str]:
    """List all distinct currency codes present across subsidiaries.

    Args:
    Returns:
        A list of ISO currency codes (e.g. ["USD", "EUR", "JPY", …]).
    """

    return list_all_currency_codes()


###############################################################################
# The list that *agent_runner.py* will import                                #
###############################################################################

TOOLS = [
    list_subsidiary_ids_excluding_country_tool,
    filter_subsidiary_ids_by_currency_tool,
    get_total_cash_for_subsidiaries_on_tool,
    absolute_difference_tool,
    get_total_domestic_cash_on_tool,   # optional / distractor
    list_all_currency_codes_tool,      # optional / distractor
]
