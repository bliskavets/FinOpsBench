import sqlite3
from typing import List, Dict, Tuple, Any

# Path to the augmented database – the generator writes to the same default name
DB_PATH = "synthetic_finance.db"

###############################################################
# Internal helpers – NOT exported
###############################################################

def _connect() -> sqlite3.Connection:
    """Open a short-lived connection to the SQLite DB.
    The caller is responsible for closing it (preferably via try/finally).
    """
    return sqlite3.connect(DB_PATH)

###############################################################
# Public tools that an agent can invoke
###############################################################
# Please keep this list in sync with the functions implemented below.
__all__ = [
    "list_available_clauses",
    "summarise_clause_description",
    "get_clause_metrics",
    "get_metric_amount",
    "calculate_effective_tax_rate",
    # Decoy / distraction helpers
    "list_outlook_years",
    "get_macroeconomic_outlook",
]


# ---------------------------------------------------------------------------
# Core tools required to answer the question
# ---------------------------------------------------------------------------

def list_available_clauses() -> List[str]:
    """Return the identifiers of all MD&A earnings-effect footnote clauses.

    Example: ["a", "b", "c", ...]
    """
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute("SELECT clause_id FROM clauses ORDER BY clause_id ASC;")
        rows = cur.fetchall()
        return [row[0] for row in rows]
    finally:
        conn.close()


def summarise_clause_description(clause_id: str) -> str:
    """Return the free-text narrative description for a given clause id."""
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT description FROM clauses WHERE clause_id = ?;",
            (clause_id.lower(),),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Clause id '{clause_id}' not found.")
        return row[0]
    finally:
        conn.close()


def get_clause_metrics(clause_id: str) -> List[str]:
    """List all metric names (e.g. 'before_tax', 'after_tax') available for a clause."""
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT metric
              FROM financial_figures
             WHERE clause_id = ?
            ORDER BY metric ASC;
            """,
            (clause_id.lower(),),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_metric_amount(clause_id: str, metric: str) -> float:
    """Fetch the numeric amount for a given metric within a clause.

    If the pair is not found, a ValueError is raised.
    """
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount
              FROM financial_figures
             WHERE clause_id = ? AND metric = ?;
            """,
            (clause_id.lower(), metric.lower()),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Metric '{metric}' not found for clause '{clause_id}'."
            )
        return row[0]
    finally:
        conn.close()


def calculate_effective_tax_rate(before_tax: float, after_tax: float) -> float:
    """Compute the effective tax rate given before-tax and after-tax earnings.

    The formula is  ((before − after) / before) × 100  and the value is rounded
    to a single decimal place to match the reporting format in the MD&A.
    """
    if before_tax == 0:
        raise ValueError("before_tax must not be zero when computing a percentage.")
    tax = before_tax - after_tax
    pct = (tax / before_tax) * 100.0
    return round(pct, 1)

# ---------------------------------------------------------------------------
# Supplementary / decoy tools – these are NOT required for the correct plan
# ---------------------------------------------------------------------------

def list_outlook_years() -> List[int]:
    """Return the years for which macroeconomic outlook data is stored (decoy)."""
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute("SELECT year FROM macroeconomic_outlook ORDER BY year ASC;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_macroeconomic_outlook(year: int) -> Dict[str, Any]:
    """Return synthetic GDP growth and inflation data for a given year (decoy)."""
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT gdp_growth, inflation, notes
              FROM macroeconomic_outlook
             WHERE year = ?;
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Year {year} not found in macroeconomic outlook table.")
        gdp_growth, inflation, notes = row
        return {
            "gdp_growth": gdp_growth,
            "inflation": inflation,
            "notes": notes,
        }
    finally:
        conn.close()