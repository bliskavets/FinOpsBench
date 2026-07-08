import sqlite3
from typing import List, Tuple, Dict

"""
This module exposes a richer set of *tools* (helper functions) that an agent
can call while trying to answer questions about the synthetic finance
scenario.  All functions are thin wrappers around the SQLite database created
by `synthetic_db_generator_augmented.py`.

Notes for tool-design decisions
------------------------------
1.  We purposefully provide **several alternative paths** to obtain the key
    numbers (total refined-product volume & yearly average price).  Some of
    these paths are two-hop (or more) while others are potential "traps" that
    an agent *might* misuse.

2.  NONE of the tools returns the final answer outright.  At minimum, the
    calling code still needs to aggregate volumes across refineries *and* to
    average the four quarterly prices before it can compute revenue.

3.  We never expose a generic "run_sql" interface – each tool is a narrowly
    scoped abstraction.
"""

DB_PATH = "synthetic_finance.db"  # location of the augmented database

###############################################################################
#  Volume-related helpers                                                     #
###############################################################################

def list_refineries() -> List[str]:
    """Return the names of all refineries stored in the database."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM refineries ORDER BY name ASC;")
        rows = cur.fetchall()
    finally:
        conn.close()
    return [r[0] for r in rows]


def list_product_groups() -> List[str]:
    """Return the textual names of all product groups (e.g. 'Gasoline')."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM product_groups ORDER BY name ASC;")
        rows = cur.fetchall()
    finally:
        conn.close()
    return [r[0] for r in rows]


def get_product_volume(refinery: str, product_group: str, year: int) -> int:
    """Return the average *daily* volume (in thousand barrels / day) produced
    by a single refinery for a given product group and year.
    If the entry does not exist, the function returns 0.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT v.volume_kbd
            FROM refinery_product_volume AS v
            JOIN refineries       AS r ON r.id = v.refinery_id
            JOIN product_groups   AS p ON p.id = v.product_id
            WHERE r.name = ?
              AND p.name = ?
              AND v.year = ?;
            """,
            (refinery, product_group, year),
        )
        row = cur.fetchone()
    finally:
        conn.close()
    return int(row[0]) if row is not None else 0


def get_yearly_total_volume_from_table(year: int) -> int:
    """Shortcut helper – returns the *pre-aggregated* total volume for the year.
    This is a valid number but using it bypasses one layer of aggregation
    (possible distraction for an agent)."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT total_volume_kbd FROM yearly_total_volume WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No yearly total volume stored for {year}.")
    finally:
        conn.close()
    return int(row[0])

###############################################################################
#  Price-related helpers                                                      #
###############################################################################

def get_quarterly_sales_prices(year: int) -> List[float]:
    """Return the four quarterly average sales prices (USD / barrel) for a year
    as a list ordered by quarter (Q1..Q4)."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT price_per_barrel
            FROM quarterly_sales_price
            WHERE year = ?
            ORDER BY quarter ASC;
            """,
            (year,),
        )
        rows = cur.fetchall()
        if len(rows) != 4:
            raise ValueError(f"Expected 4 quarterly prices for {year}, found {len(rows)}.")
    finally:
        conn.close()
    return [float(r[0]) for r in rows]


def compute_simple_average(numbers: List[float]) -> float:
    """Utility tool that computes a simple arithmetic mean of a list.
    Placed here so the agent *could* offload the calculation instead of doing
    it internally, but the tool is not mandatory for solving the task."""
    if not numbers:
        raise ValueError("Cannot average an empty list.")
    return sum(numbers) / len(numbers)

###############################################################################
#  Miscellaneous (potential distraction) tools                                #
###############################################################################

def get_random_trivia() -> str:
    """Return a piece of trivia unrelated to the core financial computation.
    This is purely noise meant to test the agent's focus."""
    return (
        "Did you know? The Robinson refinery began operations in 1906 and has "
        "undergone multiple expansions to reach its current capacity."
    )
