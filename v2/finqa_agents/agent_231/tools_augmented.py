"""tools_augmented.py
======================
A richer, more granular toolset that operates on the *augmented* synthetic
SQLite database produced by `synthetic_db_generator_augmented.py`.

Only a **subset** of these tools are strictly necessary to answer the target
question, but an agent has to chain several of them together (multi-hop) in
order to succeed.
"""

import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Database location
# ---------------------------------------------------------------------------
DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _query_one(query: str, params: tuple):
    """Execute *query* expecting exactly one row / one column result."""
    conn = sqlite3.connect(DB_PATH.as_posix())
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No result for query: {query} with params {params}")
    return row[0]

# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

def list_all_products() -> list:
    """
    Return a list of all product names present in the database.  Helpful for an
    agent to discover available products.
    """
    conn = sqlite3.connect(DB_PATH.as_posix())
    cur = conn.cursor()
    cur.execute("SELECT name FROM products ORDER BY name")
    names = [r[0] for r in cur.fetchall()]
    conn.close()
    return names


def get_product_sector(product_name: str) -> str:
    """
    Given a *product_name*, return the sector name it belongs to.
    """
    query = (
        "SELECT s.name FROM sectors s "
        "JOIN products p ON p.sector_id = s.id "
        "WHERE p.name = ?"
    )
    return _query_one(query, (product_name,))


def get_product_id(product_name: str) -> int:
    """
    Translate a human-readable *product_name* into its internal numeric id.
    This id is required by lower-level metric-access tools.
    """
    query = "SELECT id FROM products WHERE name = ?"
    return int(_query_one(query, (product_name,)))


def get_metric_id(metric_name: str) -> int:
    """
    Translate a metric's name (e.g. "sales", "operating_profit") into its
    numeric id as stored in the DB schema.
    """
    query = "SELECT id FROM metrics WHERE name = ?"
    return int(_query_one(query, (metric_name,)))


def get_yearly_metric_value(product_id: int, metric_id: int, year: int) -> float:
    """
    Fetch *value* for a particular (*product_id*, *metric_id*, *year*) triple.

    Note that the caller is responsible for converting a *product_name* /
    *metric_name* to their respective ids first (via `get_product_id` and
    `get_metric_id`).  This enforces an additional reasoning hop.
    """
    query = (
        "SELECT value FROM yearly_data "
        "WHERE product_id = ? AND metric_id = ? AND year = ?"
    )
    return float(_query_one(query, (product_id, metric_id, year)))


def calculate_percent_decrease(previous_value: float, current_value: float) -> str:
    """
    Compute the percentage decrease from *previous_value* (e.g. 5.2) to
    *current_value* (e.g. 4.1) and return a rounded string such as "21%".
    """
    if previous_value == 0:
        raise ZeroDivisionError("previous_value cannot be zero when computing a percentage change")
    pct = round((previous_value - current_value) / previous_value * 100)
    return f"{pct}%"

# ---------------------------------------------------------------------------
# Decoy / distraction tools (not needed for the optimal solution)
# ---------------------------------------------------------------------------

def get_random_financial_quote() -> str:
    """
    Return a randomly chosen inspirational quote about markets & finance.  This
    tool is *completely irrelevant* to the task but may look tempting.
    """
    import random

    quotes = [
        "Markets can remain irrational longer than you can remain solvent. – J. M. Keynes",
        "Price is what you pay; value is what you get. – Warren Buffett",
        "Know what you own, and know why you own it. – Peter Lynch",
        "Risk comes from not knowing what you're doing. – Warren Buffett",
        "In investing, what is comfortable is rarely profitable. – Robert Arnott",
    ]
    return random.choice(quotes)
