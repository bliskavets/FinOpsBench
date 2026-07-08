import sqlite3
from typing import List, Dict

DB_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _connect():
    """Return a read-only SQLite connection to the synthetic finance DB."""
    # The URI mode=ro makes the connection fail loudly if the file is missing
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------


def list_lease_types() -> List[str]:
    """Return the names of all lease types available in the database.
    Example: ["operating_premises", "commodities", "equipment", ...]
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT lease_type_name FROM lease_types ORDER BY lease_type_name;")
        return [row[0] for row in cur.fetchall()]


def get_lease_ids_by_type(lease_type_name: str) -> List[int]:
    """Given a lease type name (e.g. ``operating_premises``) return the IDs of
    all leases of that type.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT leases.lease_id
            FROM leases
            JOIN lease_types USING (lease_type_id)
            WHERE lease_type_name = ?
            ORDER BY lease_id;
            """,
            (lease_type_name,),
        )
        return [row[0] for row in cur.fetchall()]


def get_lease_description(lease_id: int) -> str:
    """Return the textual description for a given lease_id."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT description FROM leases WHERE lease_id = ?;", (lease_id,))
        result = cur.fetchone()
        if result is None:
            raise ValueError(f"Lease with id {lease_id} not found.")
        return result[0]


def get_commitment_amount(lease_id: int, fiscal_year: str) -> float:
    """Return the commitment amount (in millions USD) for a specific lease and fiscal year.
    Example: get_commitment_amount(1, "2014") -> 672.0
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount FROM lease_commitments
            WHERE lease_id = ? AND fiscal_year = ?;
            """,
            (lease_id, fiscal_year),
        )
        result = cur.fetchone()
        if result is None:
            raise ValueError(
                f"No commitment data for lease_id {lease_id} and year '{fiscal_year}'."
            )
        return float(result[0])


def get_commitment_amounts_for_years(lease_id: int, years: List[str]) -> List[float]:
    """Convenience wrapper that fetches commitment amounts for a lease over multiple years.
    Returned list is in the same order as the *years* argument.
    """
    return [get_commitment_amount(lease_id, y) for y in years]


def compute_average(numbers: List[float]) -> float:
    """Return the arithmetic mean of a list of numeric values."""
    if not numbers:
        raise ValueError("compute_average was called with an empty list.")
    return sum(numbers) / len(numbers)

# ---------------------------------------------------------------------------
# Distractor / supplementary tools (not necessary for the optimal plan)
# ---------------------------------------------------------------------------


def get_total_operating_commitment_by_year(fiscal_year: str) -> float:
    """Return the **total** operating-premises commitment across *all* operating leases for a fiscal year.
    This intentionally aggregates both the master lease and other branches, which can lead
    to wrong answers if used naively.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT SUM(amount)
            FROM lease_commitments lc
            JOIN leases l  ON lc.lease_id = l.lease_id
            JOIN lease_types lt ON l.lease_type_id = lt.lease_type_id
            WHERE lt.lease_type_name = 'operating_premises'
              AND lc.fiscal_year = ?;
            """,
            (fiscal_year,),
        )
        result = cur.fetchone()[0]
        if result is None:
            raise ValueError(f"No operating-premises commitments found for year {fiscal_year}.")
        return float(result)
