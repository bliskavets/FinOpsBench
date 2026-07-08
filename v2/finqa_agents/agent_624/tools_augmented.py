import sqlite3
from typing import List, Optional

"""
Augmented tools providing controlled access to the synthetic_finance.db created
by synthetic_db_generator_augmented.py.  Each tool is intentionally narrow in
scope so that an agent needs to compose several of them (multi-hop) to arrive
at the final answer.

The database schema (relevant pieces):
    contract_types(id, name, risk_family)
    derivative_notional(year, contract_type_id, notional_millions)
    derivative_notional_quarter(year, quarter, contract_type_id, notional_millions)  # distractor
    hedging_designations(designation_id, designation_name)                            # distractor
    contract_designations(year, contract_type_id, designation_id)                     # distractor
"""

DB_PATH = "synthetic_finance.db"  # default path used by the DB generator

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Run a SELECT returning one row, one column."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


def _fetch_column(query: str, params: tuple) -> List:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]

# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

def get_contract_type_id(contract_name: str) -> int:
    """Return the unique identifier for a given derivative contract type name.

    Example: get_contract_type_id("interest rate contracts") -> 2
    """
    val = _fetch_single_value(
        "SELECT id FROM contract_types WHERE name = ?", (contract_name,)
    )
    if val is None:
        raise ValueError(f"Unknown contract type name: {contract_name}")
    return int(val)


def list_all_contract_type_ids(year: int) -> List[int]:
    """List every contract_type_id that has a notional entry for the specified year.
    The order is not defined.
    """
    ids = _fetch_column(
        """
        SELECT DISTINCT contract_type_id
        FROM derivative_notional
        WHERE year = ?
        """,
        (year,),
    )
    return [int(i) for i in ids]


def get_notional_amount(year: int, contract_type_id: int) -> float:
    """Return the annual notional amount (in millions) for the given contract and year."""
    val = _fetch_single_value(
        """
        SELECT notional_millions
        FROM derivative_notional
        WHERE year = ? AND contract_type_id = ?
        """,
        (year, contract_type_id),
    )
    if val is None:
        raise ValueError(
            f"No notional entry for contract_type_id={contract_type_id} in {year}"
        )
    return float(val)


# ------------------------------- Distractor tools ---------------------------

def get_quarterly_notional(year: int, quarter: int, contract_type_id: int) -> float:
    """Return the quarterly notional amount (in millions).
    This information is *not* needed for the target question but might tempt an
    agent down a rabbit hole.
    """
    val = _fetch_single_value(
        """
        SELECT notional_millions
        FROM derivative_notional_quarter
        WHERE year = ? AND quarter = ? AND contract_type_id = ?
        """,
        (year, quarter, contract_type_id),
    )
    if val is None:
        raise ValueError(
            f"No quarterly data for contract_type_id={contract_type_id}, year={year}, Q{quarter}"
        )
    return float(val)


def get_designations_for_contract(year: int, contract_type_id: int) -> List[str]:
    """Return hedging designation names linked to a contract for a given year.
    Pure distractor – irrelevant to the computation we care about.
    """
    query = """
        SELECT hd.designation_name
        FROM contract_designations cd
        JOIN hedging_designations hd ON hd.designation_id = cd.designation_id
        WHERE cd.year = ? AND cd.contract_type_id = ?
    """
    return _fetch_column(query, (year, contract_type_id))


# ----------------------------- Utility tool ---------------------------------

def calculate_percentage(part: float, whole: float) -> float:
    """Return part / whole * 100 rounded to one decimal place."""
    if whole == 0:
        raise ZeroDivisionError("Cannot calculate percentage with zero denominator")
    return round((part / whole) * 100, 1)
