import sqlite3
from functools import lru_cache
from typing import List, Tuple

"""
Augmented toolbox (step 6)
=========================
These helper functions constitute the public interface an autonomous agent
will rely on to navigate the **augmented** synthetic database produced in
`synthetic_db_generator_augmented.py`.

The idea is to provide small, composable abstractions.  None of the functions
alone is sufficient to reach the final answer; instead, the agent must chain
multiple calls (e.g., find the correct company ➜ retrieve the right monetary
figures ➜ calculate the percentage).

All amounts are expressed **in millions of U.S. dollars** exactly as stored in
the database.
"""

DB_PATH = "synthetic_finance.db"  # default path created by the generator

# ---------------------------------------------------------------------------
# Internal helpers (non-tooling)
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a *new* SQLite connection to the augmented synthetic DB."""
    return sqlite3.connect(DB_PATH)


def _normalize(text: str) -> str:
    """Simple normalisation helper: lower-cases and strips whitespace."""
    return text.lower().strip()


# ---------------------------------------------------------------------------
# Public tools exposed to the agent
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return the list of company names present in the database."""
    query = "SELECT name FROM companies ORDER BY name;"
    with _get_connection() as con:
        return [row[0] for row in con.execute(query)]


@lru_cache(maxsize=None)
def get_company_id(company_name: str) -> int:
    """Resolve a company name to its internal numeric identifier."""
    query = "SELECT id FROM companies WHERE LOWER(name)=?;"
    with _get_connection() as con:
        row = con.execute(query, (_normalize(company_name),)).fetchone()
        if row is None:
            raise ValueError(f"Company '{company_name}' not found in database")
        return int(row[0])


def list_obligation_types() -> List[str]:
    """Return every obligation type recorded in the DB (name field)."""
    query = "SELECT name FROM obligation_types ORDER BY name;"
    with _get_connection() as con:
        return [row[0] for row in con.execute(query)]


def get_obligation_amount(company_name: str, obligation_type: str, year: int) -> float:
    """
    Fetch the monetary *amount* (in millions USD) for a given company /
    obligation type / year triple.

    Parameters
    ----------
    company_name : str
        Human-readable company name, case-insensitive (e.g., "Citigroup").
    obligation_type : str
        Obligation type as stored in the disclosure (e.g., "long-term debt obligations").
        Matching is case-insensitive and ignores superfluous spaces.
    year : int
        Calendar year to retrieve.
    """
    company_id = get_company_id(company_name)

    # Resolve obligation_type → id
    with _get_connection() as con:
        row = con.execute(
            "SELECT id FROM obligation_types WHERE LOWER(name)=?;",
            (_normalize(obligation_type),),
        ).fetchone()
        if row is None:
            raise ValueError(f"Unknown obligation type '{obligation_type}'")
        obligation_type_id = int(row[0])

        row = con.execute(
            """
            SELECT amount
            FROM obligation_amounts
            WHERE company_id=? AND obligation_type_id=? AND year=?
            """,
            (company_id, obligation_type_id, year),
        ).fetchone()
        if row is None:
            raise ValueError(
                f"No amount found for {company_name} / {obligation_type} / {year}"
            )
        return float(row[0])


def list_obligations_for_company_year(company_name: str, year: int) -> List[Tuple[str, float]]:
    """
    Return *all* (obligation_type, amount) pairs recorded for a given company & year.
    Useful when the agent wants to compute aggregates on its own.
    """
    company_id = get_company_id(company_name)
    query = (
        """
        SELECT ot.name, oa.amount
        FROM obligation_amounts oa
        JOIN obligation_types ot ON ot.id = oa.obligation_type_id
        WHERE oa.company_id=? AND oa.year=?
        ORDER BY ot.name
        """
    )
    with _get_connection() as con:
        return [(name, float(amount)) for name, amount in con.execute(query, (company_id, year))]


def compute_total_contractual_obligations(company_name: str, year: int) -> float:
    """
    Compute the *sum* of all contractual obligation amounts recorded for the
    specified company & year.

    Even though a direct "total" line is present in the database for Citigroup,
    this helper purposefully *re-sums* the components, encouraging a potential
    agent to decide whether to trust the stored aggregate or to build it.
    """
    records = list_obligations_for_company_year(company_name, year)
    return sum(amount for _name, amount in records)


def compute_percentage(part: float, whole: float, decimals: int = 1) -> str:
    """Same utility as in the base toolbox: return a nicely formatted percent."""
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage with a zero denominator")
    pct = round(part / whole * 100, decimals)
    # Guarantee fixed number of decimal places (e.g., 67.0 → "67.0%")
    fmt = f"{pct:.{decimals}f}%" if decimals > 0 else f"{int(pct)}%"
    return fmt
