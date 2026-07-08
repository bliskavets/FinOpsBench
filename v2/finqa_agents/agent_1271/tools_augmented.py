"""tools_augmented.py
A richer set of tools that operate on the **augmented** synthetic_finance.db
produced by `synthetic_db_generator_augmented.py`.
The tools intentionally expose only *business* concepts – instruments, metrics
and units – while hiding raw SQL, so that an agent must chain several tool
calls to arrive at the final answer.
"""

import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"

############################
# Internal helpers (private)
############################

def _one(query: str, params: tuple):
    """Return first column of the first row or None."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    return row[0] if row else None


def _all(query: str, params: tuple = ()):  # -> List[sqlite3.Row]
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        return cur.fetchall()

####################################
# Tools exposed to the language model
####################################

def search_instruments(keyword: str) -> List[str]:
    """Return canonical instrument names whose name or synonyms contain *keyword*.

    This tool helps an agent discover the exact stored wording for an
    instrument when only a fuzzy idea is known (e.g. "letters of credit").
    """
    kw = f"%{keyword.lower()}%"
    rows = _all(
        """
        SELECT name FROM instruments WHERE LOWER(name) LIKE ?
        UNION
        SELECT i.name FROM instrument_synonyms s
        JOIN instruments i ON i.id = s.instrument_id
        WHERE LOWER(s.synonym) LIKE ?
        ORDER BY name
        """,
        (kw, kw),
    )
    return [r[0] for r in rows]


def list_metrics() -> List[str]:
    """Return the list of metric names available in the system."""
    rows = _all("SELECT name FROM metrics ORDER BY name")
    return [r[0] for r in rows]


def list_units() -> List[str]:
    """Return the measurement units recognised by the system."""
    rows = _all("SELECT name FROM units ORDER BY id")
    return [r[0] for r in rows]


def get_gross_contractual_amount(
    instrument_name: str, year: int, unit: str = "millions"
) -> Optional[float]:
    """Retrieve *gross contractual amount* for a given instrument & year.

    The numeric value is returned in the requested unit (default = millions).
    If the underlying data are stored in a different unit, conversion is
    transparently applied.
    """
    # resolve ids
    instr_id = _one(
        "SELECT id FROM instruments WHERE LOWER(name) = LOWER(?)", (instrument_name,)
    )
    if instr_id is None:
        return None

    metric_id = _one(
        "SELECT id FROM metrics WHERE name = 'gross contractual amount'", ()
    )

    row = _all(
        """
        SELECT v.amount, u_from.name AS from_unit, u_from.to_base_multiplier AS from_mul,
               u_to.to_base_multiplier   AS to_mul
        FROM yearly_values v
        JOIN units u_from ON u_from.id = v.unit_id
        JOIN units u_to   ON u_to.name = ?
        WHERE v.instrument_id = ? AND v.metric_id = ? AND v.year = ?
        """,
        (unit, instr_id, metric_id, year),
    )
    if not row:
        return None
    r = row[0]
    amount_in_base = r["amount"] * r["from_mul"]
    converted = amount_in_base / r["to_mul"]
    return converted


def list_years_for_instrument(instrument_name: str) -> List[int]:
    """Return the years for which *gross contractual amount* is available."""
    instr_id = _one(
        "SELECT id FROM instruments WHERE LOWER(name)=LOWER(?)", (instrument_name,)
    )
    if instr_id is None:
        return []
    metric_id = _one(
        "SELECT id FROM metrics WHERE name='gross contractual amount'", ()
    )
    rows = _all(
        "SELECT year FROM yearly_values WHERE instrument_id=? AND metric_id=? ORDER BY year",
        (instr_id, metric_id),
    )
    return [r[0] for r in rows]


def convert_unit(amount: float, from_unit: str, to_unit: str) -> float:
    """Convert *amount* from one recognised unit into another."""
    from_mul = _one("SELECT to_base_multiplier FROM units WHERE name=?", (from_unit,))
    to_mul = _one("SELECT to_base_multiplier FROM units WHERE name=?", (to_unit,))
    if from_mul is None or to_mul is None:
        raise ValueError("Unknown unit(s) provided.")
    return amount * from_mul / to_mul


def compute_percentage_change(old_amount: float, new_amount: float, decimals: int = 1) -> str:
    """Compute percentage change formatted with a % suffix."""
    if old_amount == 0:
        raise ValueError("Cannot compute percentage change from a zero baseline.")
    pct = (new_amount - old_amount) / old_amount * 100.0
    pct = round(pct, decimals)
    return f"{pct:.{decimals}f}%"  # sign included automatically by formatting

###########################
# Decoy / distraction tools
###########################

def get_average_daily_balance(instrument_name: str, year: int) -> Optional[float]:
    """Decoy tool – returns *average daily balance* if present. Not useful for this task."""
    instr_id = _one(
        "SELECT id FROM instruments WHERE LOWER(name)=LOWER(?)", (instrument_name,)
    )
    if instr_id is None:
        return None
    metric_id = _one("SELECT id FROM metrics WHERE name='average daily balance'", ())
    row = _one(
        "SELECT amount FROM yearly_values WHERE instrument_id=? AND metric_id=? AND year=?",
        (instr_id, metric_id, year),
    )
    return row
