from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose *smolagents*-compatible wrappers around the helper functions that live
in ``tools_augmented.py``.

The ``agent_runner.py`` script imports a symbol called ``TOOLS`` from this
module.  That symbol must be a **list** whose items are *smolagents* ``Tool``
objects.  Each ``Tool`` is produced by decorating one of our domain helper
functions with ``@smolagents.tools.tool`` (aliased locally as
``@_make_tool``).
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Raw, domain-specific helper functions (NOT smolagents Tools yet)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_pool_names,
    find_pools_by_keyword,
    get_allowance_billion_for_pool,
    get_carrying_amount_billion_for_pool,
    get_misc_metric_for_pool,
    get_pools_in_category,
)

###############################################################################
# Wrap each raw helper in a smolagents Tool with a fully-specified docstring
###############################################################################


@_make_tool
def list_all_pool_names_tool() -> List[str]:
    """Return the **names** of every loan-pool stored in the synthetic finance DB.

    Args:
        None
    Returns:
        A list with one string per pool name (sorted alphabetically in the
        underlying helper).
    """

    return list_all_pool_names()


@_make_tool
def find_pools_by_keyword_tool(keyword: str) -> List[str]:
    """Return pool names that *case-insensitively* contain ``keyword``.

    Args:
        keyword: Sub-string to search for inside pool names.  The comparison is
            case-insensitive and may match anywhere within the pool name.
    Returns:
        A list of pool names (strings) whose text contains ``keyword``.
    """

    return find_pools_by_keyword(keyword)


@_make_tool
def get_allowance_billion_for_pool_tool(pool_name: str) -> float:
    """Fetch *allowance for loan losses* for ``pool_name``.

    Args:
        pool_name: Exact pool name, as returned by the listing / search tools.
    Returns:
        Allowance for loan losses expressed in **billions of USD**.
    """

    return get_allowance_billion_for_pool(pool_name)


@_make_tool
def get_carrying_amount_billion_for_pool_tool(pool_name: str) -> float:
    """Fetch *net aggregate carrying amount* for ``pool_name``.

    Args:
        pool_name: Exact pool name, as returned by the listing / search tools.
    Returns:
        Net aggregate carrying amount expressed in **billions of USD**.
    """

    return get_carrying_amount_billion_for_pool(pool_name)


@_make_tool
def get_misc_metric_for_pool_tool(pool_name: str, metric_name: str) -> Optional[float]:
    """Return an unrelated (miscellaneous) metric for ``pool_name`` if present.

    Args:
        pool_name: Loan-pool whose metric should be fetched.
        metric_name: Name/label of the desired metric (e.g. "average_default_rate").
    Returns:
        The metric value as a ``float`` if the metric exists; otherwise ``None``.
    """

    return get_misc_metric_for_pool(pool_name, metric_name)


@_make_tool
def get_pools_in_category_tool(category: str) -> List[str]:
    """List pools that belong to the specified *category* (e.g., "mortgage").

    Args:
        category: Category label to filter by.  Must exactly match the value
            stored in the DB (case-sensitive).
    Returns:
        A list of pool names that fall under the given ``category``.
    """

    return get_pools_in_category(category)


###############################################################################
# Public export – this is what agent_runner.py imports
###############################################################################

TOOLS = [
    list_all_pool_names_tool,
    find_pools_by_keyword_tool,
    get_allowance_billion_for_pool_tool,
    get_carrying_amount_billion_for_pool_tool,
    get_misc_metric_for_pool_tool,
    get_pools_in_category_tool,
]
