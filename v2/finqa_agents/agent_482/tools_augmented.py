import sqlite3
from typing import Dict, List, Tuple

"""
Augmented Toolset (Step 6)
-------------------------
These tools expose *higher-level* operations that an agent can invoke while
remaining agnostic of the underlying SQL schema introduced in
`synthetic_db_generator_augmented.py`.

The design purposefully breaks the journey to the final answer into multiple
atomic calls so that an autonomous reasoning agent must chain them together in
several hops.  Additional "distractor" tools are provided which are *not*
necessary for the correct solution but look plausibly useful.
"""

DB_PATH = "synthetic_finance.db"  # default location of the generated DB

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _connect_readonly() -> sqlite3.Connection:
    """Return a connection opened in read-only mode (URI flag)."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Core tools that are actually required to reach the answer
# ---------------------------------------------------------------------------

def search_items(keyword: str) -> List[str]:
    """
    Return a list of **item names** that *contain* the given keyword
    (case-insensitive).  Helpful for discovery when the exact canonical name is
    unknown.
    Example ⇒  search_items("equity")  →  ["common shareholders 2019 equity", …]
    """
    kw = f"%{keyword.lower()}%"
    conn = _connect_readonly()
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM items WHERE lower(name) LIKE ? ORDER BY name", (kw,))
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_item_id(item_name: str) -> int:
    """
    Translate a human-readable *item_name* into its internal integer `item_id`.
    Raises a ValueError if the name is not found (exact match, case-insensitive).
    """
    conn = _connect_readonly()
    try:
        cur = conn.cursor()
        cur.execute("SELECT item_id FROM items WHERE lower(name)=lower(?)", (item_name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Item '{item_name}' not found in database.")
        return int(row[0])
    finally:
        conn.close()


def get_yearly_balance(item_id: int, year: int) -> float:
    """
    Retrieve the *amount_mil* stored in `yearly_balances` for the specified
    `item_id` and `year`.
    """
    conn = _connect_readonly()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_mil
            FROM yearly_balances
            WHERE item_id = ? AND year = ?
            """,
            (item_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Balance for item_id={item_id} in year={year} not found.")
        return float(row[0])
    finally:
        conn.close()


def compute_percentage_change(new_value: float, old_value: float, decimals: int = 1) -> str:
    """
    Calculate percentage change from *old_value* to *new_value* and return a
    formatted string (e.g., "3.3%").  Raises if *old_value* == 0.
    """
    if old_value == 0:
        raise ValueError("Cannot compute percentage change from a zero baseline.")
    pct = (new_value - old_value) / old_value * 100.0
    return f"{pct:.{decimals}f}%"

# ---------------------------------------------------------------------------
# Supplementary / distractor tools (not required for the answer)
# ---------------------------------------------------------------------------

def get_quarterly_balance(item_id: int, year: int, quarter: int) -> float:
    """
    Return the quarterly balance (amount_mil) for an item.  Quarter must be 1-4.
    (This data exists but is irrelevant for the target question.)
    """
    if quarter not in (1, 2, 3, 4):
        raise ValueError("Quarter must be between 1 and 4 inclusive.")
    conn = _connect_readonly()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_mil
            FROM quarterly_balances
            WHERE item_id = ? AND year = ? AND quarter = ?
            """,
            (item_id, year, quarter),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("Quarterly balance not found for given parameters.")
        return float(row[0])
    finally:
        conn.close()


def list_fx_rates(year: int) -> List[Tuple[str, float]]:
    """
    Fetch foreign-exchange rates to USD for a specific year.  Purely noise for
    our use-case but potentially tempting for an agent.
    Returns a list of (currency, rate_to_usd).
    """
    conn = _connect_readonly()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT currency, rate_to_usd
            FROM currency_fx_rates
            WHERE year = ?
            ORDER BY currency
            """,
            (year,),
        )
        return [(row[0], float(row[1])) for row in cur.fetchall()]
    finally:
        conn.close()


# Re-export a simple alias mirroring the original minimal tool for convenience
get_yearly_balance_by_name = lambda name, year: get_yearly_balance(get_item_id(name), year)
