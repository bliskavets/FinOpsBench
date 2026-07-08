import sqlite3
from typing import List, Tuple, Optional

"""
A richer set of abstraction tools that sit on top of the *augmented* synthetic_finance.db
schema produced by synthetic_db_generator_augmented.py.

The database now stores maturity figures in a table (maturity_schedule) that is keyed by a
"section" (Debt Maturities, Capital Leases, …) and may be expressed in heterogeneous
units (USD, USD_thousands, etc.).  An agent therefore needs several steps to obtain a
figure in plain U.S. dollars and then calculate a growth rate.

This module purposefully splits the journey into multiple hops:
    1. resolve_section_id          – mapping from a human-readable section name to the PK
    2. fetch_raw_maturity          – pulls the (amount, unit) tuple for a given year/section
    3. convert_to_usd              – uses the unit_multipliers helper table
    4. calc_percentage_growth      – final arithmetic

Additional helper tools such as list_sections() and list_years_for_section() are offered
as plausible distractors.  None of them alone is sufficient to reach the answer.
"""

DB_PATH = "synthetic_finance.db"  # default location – can be overridden by tests if needed

###############################################################################
# Core helpers
###############################################################################

def _fetch_one(query: str, params: Tuple) -> Optional[Tuple]:
    """Internal convenience function: execute *query* with *params* and return first row."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()
    finally:
        conn.close()

###############################################################################
# Public Tool API (each function = a callable tool for an agent)              #
###############################################################################

def list_sections() -> List[str]:
    """Return the names of all statement sections available in the database."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM financial_statement_sections ORDER BY name;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def resolve_section_id(section_name: str) -> Optional[int]:
    """Translate a human-readable *section_name* to its numeric primary-key id.

    Returns the id as an int if the section exists, otherwise None.
    """
    row = _fetch_one(
        "SELECT id FROM financial_statement_sections WHERE name = ?;", (section_name,)
    )
    return row[0] if row else None


def list_years_for_section(section_name: str) -> List[int]:
    """Return all fiscal years that have a maturity entry for *section_name*."""
    sec_id = resolve_section_id(section_name)
    if sec_id is None:
        return []
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT year FROM maturity_schedule WHERE section_id = ? ORDER BY year;",
            (sec_id,),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def fetch_raw_maturity(section_name: str, year: int) -> Optional[Tuple[int, str]]:
    """Fetch the (amount, unit) pair exactly as stored in the DB for *section_name* and *year*.

    Returns None if the row does not exist.
    """
    sec_id = resolve_section_id(section_name)
    if sec_id is None:
        return None
    row = _fetch_one(
        """
        SELECT amount, unit
          FROM maturity_schedule
         WHERE section_id = ? AND year = ?;
        """,
        (sec_id, year),
    )
    if row:
        amt, unit = row
        return int(amt), unit
    return None


def convert_to_usd(amount: int, unit: str) -> Optional[int]:
    """Convert *amount* expressed in *unit* into plain U.S. dollars.

    Looks up the multiplier inside unit_multipliers and applies it.  Returns None if
    the *unit* is unknown.
    """
    row = _fetch_one(
        "SELECT multiplier FROM unit_multipliers WHERE unit = ?;", (unit,)
    )
    if row is None:
        return None
    multiplier = row[0]
    return amount * multiplier


def calc_percentage_growth(start_value: int, end_value: int) -> str:
    """Compute (end - start) / start * 100 and round to nearest whole number.

    The string is returned with a '%' suffix as normally reported in MD&A disclosures.
    """
    if start_value == 0:
        raise ValueError("Start value cannot be zero when calculating growth rate")
    growth = (end_value - start_value) / start_value * 100
    return f"{round(growth)}%"

###############################################################################
# Extra, potentially distracting, utilities
###############################################################################

def fetch_average_maturity(section_name: str) -> Optional[float]:
    """Return the average raw maturity amount (without unit conversion) for the given section."""
    sec_id = resolve_section_id(section_name)
    if sec_id is None:
        return None
    row = _fetch_one(
        "SELECT AVG(amount) FROM maturity_schedule WHERE section_id = ?;", (sec_id,)
    )
    if row and row[0] is not None:
        return float(row[0])
    return None
