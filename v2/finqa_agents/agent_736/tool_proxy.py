"""tool_proxy.py
Expose the same finance-domain helper functions found in *tools_augmented.py*
as smolagents-compatible Tool objects so that *agent_runner.py* can import a
single list named ``TOOLS``.
"""

from __future__ import annotations

from typing import Dict, List, Optional

# ---------------------------------------------------------------------------
# Domain helpers (direct DB / glossary access)                                
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_financial_statement_id,
    get_balance_sheet_items,
    list_item_names_for_year,
    get_item_amount_for_year,
    get_glossary_definition,
    get_financial_ratio,
    sample_random_balance_sheet_items,
    compute_current_ratio_from_items,
)

# ---------------------------------------------------------------------------
# smolagents decorator – turns a plain function into a Tool object            
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool  # type: ignore

# ---------------------------------------------------------------------------
# 1. Wrapper for `get_financial_statement_id`                                  
# ---------------------------------------------------------------------------

@_make_tool
def get_financial_statement_id_tool(year: int, statement_type: str = "Balance Sheet") -> int:
    """Return the internal identifier (*statement_id*) of a financial statement.

    Args:
        year: Fiscal year whose statement id is requested (e.g., 2008).
        statement_type: Statement category (default: "Balance Sheet").

    Returns:
        The statement id if present; otherwise **-1**.
    """

    return get_financial_statement_id(year, statement_type)


# ---------------------------------------------------------------------------
# 2. Wrapper for `get_balance_sheet_items`                                     
# ---------------------------------------------------------------------------

@_make_tool
def get_balance_sheet_items_tool(statement_id: int) -> Dict[str, int]:
    """Return all balance-sheet items belonging to *statement_id*.

    Args:
        statement_id: Identifier obtained via ``get_financial_statement_id``.

    Returns:
        Mapping ``{item_name: amount_millions}``.  Empty dict if id is invalid.
    """

    return get_balance_sheet_items(statement_id)


# ---------------------------------------------------------------------------
# 3. Wrapper for `list_item_names_for_year`                                    
# ---------------------------------------------------------------------------

@_make_tool
def list_item_names_for_year_tool(year: int) -> List[str]:
    """List every balance-sheet line-item recorded for *year*.

    Args:
        year: Fiscal year of interest.
    Returns:
        A list of line-item names.
    """

    return list_item_names_for_year(year)


# ---------------------------------------------------------------------------
# 4. Wrapper for `get_item_amount_for_year`                                    
# ---------------------------------------------------------------------------

@_make_tool
def get_item_amount_for_year_tool(year: int, item_name: str) -> Optional[int]:
    """Fetch the numeric amount (in millions) of *item_name* for *year*.

    Args:
        year: Fiscal year (e.g., 2008).
        item_name: Exact balance-sheet item name (case-insensitive).
    Returns:
        Amount in millions of USD if present; otherwise **None**.
    """

    return get_item_amount_for_year(year, item_name)


# ---------------------------------------------------------------------------
# 5. Wrapper for `get_glossary_definition`                                     
# ---------------------------------------------------------------------------

@_make_tool
def get_glossary_definition_tool(term: str) -> Optional[str]:
    """Return the glossary definition of a finance term, if available.

    Args:
        term: Finance keyword, e.g., "Working Capital".
    Returns:
        Definition text or **None** if absent.
    """

    return get_glossary_definition(term)


# ---------------------------------------------------------------------------
# 6. Wrapper for `get_financial_ratio`                                         
# ---------------------------------------------------------------------------

@_make_tool
def get_financial_ratio_tool(year: int, ratio_name: str) -> Optional[float]:
    """Retrieve a pre-computed financial ratio for *year*.

    Args:
        year: Fiscal year (e.g., 2008).
        ratio_name: Ratio name, e.g., "Debt-to-Equity".
    Returns:
        Ratio value or **None** if not stored.
    """

    return get_financial_ratio(year, ratio_name)


# ---------------------------------------------------------------------------
# 7. Wrapper for `sample_random_balance_sheet_items`                           
# ---------------------------------------------------------------------------

@_make_tool
def sample_random_balance_sheet_items_tool(year: int, n: int = 3) -> Dict[str, int]:
    """Return *n* random balance-sheet items for exploratory purposes.

    Args:
        year: Fiscal year from which to sample.
        n: Number of random items (default: 3).
    Returns:
        Mapping ``{item_name: amount_millions}`` with *n* random rows.
    """

    return sample_random_balance_sheet_items(year, n)


# ---------------------------------------------------------------------------
# 8. Wrapper for `compute_current_ratio_from_items`                            
# ---------------------------------------------------------------------------

@_make_tool
def compute_current_ratio_from_items_tool(year: int) -> Optional[float]:
    """Compute Current Ratio = Current Assets ÷ Current Liabilities for *year*.

    Args:
        year: Fiscal year.
    Returns:
        Current Ratio as float, or **None** if inputs missing.
    """

    return compute_current_ratio_from_items(year)


# ---------------------------------------------------------------------------
# 🔗  Aggregate wrappers into the list expected by *agent_runner.py*           
# ---------------------------------------------------------------------------

TOOLS = [
    get_financial_statement_id_tool,
    get_balance_sheet_items_tool,
    list_item_names_for_year_tool,
    get_item_amount_for_year_tool,
    get_glossary_definition_tool,
    get_financial_ratio_tool,
    sample_random_balance_sheet_items_tool,
    compute_current_ratio_from_items_tool,
]
