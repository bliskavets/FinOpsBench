import sqlite3
from pathlib import Path
from typing import List, Dict, Optional, Any

"""
Augmented Tool Set
==================
These helper-functions constitute the public tool interface that an
LLM-based agent will be allowed to call when reasoning about the question:

    "What would be the total common stock par value if all authorized shares 
    were outstanding?"

They are built on top of the *augmented* synthetic database produced by
`synthetic_db_generator_augmented.py` and purposely reveal only small,
well-defined slices of information.  The goal is to force the agent to
chain multiple tool calls in order to arrive at the correct answer, while
also providing several attractive but ultimately irrelevant avenues of
exploration.

IMPORTANT:  No function gives unrestricted SQL access; each one represents
an abstract business query that could realistically exist in a financial
analysis context.
"""

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helper utilities (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _run_query_single(query: str, params: tuple) -> Any:
    """Execute *query* expecting exactly one row / one column back."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "Synthetic finance database not found – run the DB generator first."
        )

    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Requested value not found in database.")
        return row[0]


def _run_query_all(query: str, params: tuple = ()) -> List[sqlite3.Row]:
    """Return the full result set for *query* as a list of sqlite3.Row."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "Synthetic finance database not found – run the DB generator first."
        )
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

# 1) Company search / identification tools ----------------------------------

def search_companies_by_keyword(keyword: str) -> List[str]:
    """Return a list of company names that *contain* the supplied *keyword*
    case-insensitively.  Allows the agent to discover company names when it
    does not know the exact spelling.
    Example:
        >>> search_companies_by_keyword("Skyworks")
        ["Skyworks Solutions, Inc."]
    """
    keyword_like = f"%{keyword.lower()}%"
    rows = _run_query_all(
        "SELECT name FROM companies WHERE LOWER(name) LIKE ?;", (keyword_like,)
    )
    return [r["name"] for r in rows]


def get_company_id(company_name: str) -> int:
    """Given the exact *company_name*, return its internal numeric ID."""
    return int(
        _run_query_single(
            "SELECT id FROM companies WHERE name = ?;", (company_name,)
        )
    )

# 2) Share-class discovery tools --------------------------------------------

def list_share_classes_for_company(company_id: int) -> List[Dict[str, Any]]:
    """Return a list of all share classes for *company_id* with their
    symbols and share types.
    Each list element is a dict:
        {"share_class_id": int, "class_symbol": str, "share_type": str}
    """
    rows = _run_query_all(
        """
        SELECT id AS share_class_id, class_symbol, share_type
        FROM share_classes
        WHERE company_id = ?;
        """,
        (company_id,),
    )
    return [dict(r) for r in rows]


def get_share_class_id(company_id: int, share_type: str) -> int:
    """Return the first share-class ID for the specified *share_type*
    ("common", "preferred", …) belonging to *company_id*.
    """
    return int(
        _run_query_single(
            """
            SELECT id FROM share_classes
            WHERE company_id = ? AND LOWER(share_type) = LOWER(?);
            """,
            (company_id, share_type),
        )
    )

# 3) Authorised share count / par value tools --------------------------------

def get_authorised_shares(share_class_id: int) -> int:
    """Return the *most recent* authorised share count for *share_class_id*.
    In this simplified dataset, there is only one row but the abstraction
    allows for future extensions with multiple authorisation events.
    """
    return int(
        _run_query_single(
            """
            SELECT authorised_shares
            FROM authorisations
            WHERE share_class_id = ?
            ORDER BY board_approval_date DESC
            LIMIT 1;
            """,
            (share_class_id,),
        )
    )


def get_par_value(share_class_id: int) -> Optional[float]:
    """Return the *current* par value (in USD) for *share_class_id*.
    Returns None if the stock is no-par.
    """
    value = _run_query_single(
        """
        SELECT par_value
        FROM par_values
        WHERE share_class_id = ?
        ORDER BY effective_date DESC
        LIMIT 1;
        """,
        (share_class_id,),
    )
    return float(value) if value is not None else None

# 4) Calculator helper -------------------------------------------------------

def compute_total_par_value(share_count: int, par_value: float) -> int:
    """Return *share_count × par_value* rounded to an integer.  Raises
    ValueError if *par_value* is None.
    """
    if par_value is None:
        raise ValueError("Cannot compute total par value for stock without par value.")
    return int(round(share_count * par_value))

# 5) Distractor / noise tools ------------------------------------------------

def get_latest_market_price(company_name: str) -> float:
    """Return the most recent synthetic market price of *company_name* stock.
    *This information is completely irrelevant to the target question but may
    tempt careless reasoning chains.*
    """
    company_id = get_company_id(company_name)
    price = _run_query_single(
        """
        SELECT price
        FROM market_prices
        WHERE company_id = ?
        ORDER BY price_date DESC
        LIMIT 1;
        """,
        (company_id,),
    )
    return float(price)

# Public interface (exported names) -----------------------------------------
__all__ = [
    "search_companies_by_keyword",
    "get_company_id",
    "list_share_classes_for_company",
    "get_share_class_id",
    "get_authorised_shares",
    "get_par_value",
    "compute_total_par_value",
    # Noise tool purposely exported
    "get_latest_market_price",
]