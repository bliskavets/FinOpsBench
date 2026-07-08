import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper – *not* exposed to the agent.
# ---------------------------------------------------------------------------

def _query_db(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a read-only query and return the rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tools the agent can call.
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return all company names present in the database, alphabetically sorted."""
    rows = _query_db("SELECT company_name FROM companies ORDER BY company_name;")
    return [r[0] for r in rows]


def fetch_company_id(company_name: str) -> int:
    """Return the internal id for a given company name."""
    rows = _query_db(
        "SELECT company_id FROM companies WHERE company_name = ?;", (company_name,)
    )
    if not rows:
        raise ValueError(f"Unknown company '{company_name}'.")
    return rows[0][0]


def list_fiscal_years() -> List[int]:
    """Return every fiscal year for which *any* data exists (sorted)."""
    rows = _query_db("SELECT fiscal_year FROM years ORDER BY fiscal_year;")
    return [r[0] for r in rows]


def fetch_year_id(fiscal_year: int) -> int:
    """Return the internal id for a fiscal year (e.g. 2015)."""
    rows = _query_db("SELECT year_id FROM years WHERE fiscal_year = ?;", (fiscal_year,))
    if not rows:
        raise ValueError(f"Fiscal year {fiscal_year} not found.")
    return rows[0][0]


def fetch_option_pricing(company_id: int, year_id: int) -> float:
    """Return the fair-value-per-option (USD) for the (company, year) pair."""
    rows = _query_db(
        """
        SELECT fair_value_per_option
        FROM option_pricing
        WHERE company_id = ? AND year_id = ?;
        """,
        (company_id, year_id),
    )
    if not rows:
        raise ValueError("No pricing found for the given company/year combination.")
    return rows[0][0]

# ---------------------------------------------------------------------------
# Numeric helper – identical to minimal environment but re-exported here so the
# agent has everything it needs in one toolkit.
# ---------------------------------------------------------------------------

def compute_percent_change(old_value: float, new_value: float) -> float:
    """Compute percent change from *old_value* to *new_value* (raw float)."""
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing percent change.")
    return (new_value - old_value) / old_value * 100.0

# ---------------------------------------------------------------------------
# Distractor / richer-context tools – these are *not* required to answer the
# target question but are visible to the agent, potentially increasing the
# search space.
# ---------------------------------------------------------------------------

def list_annotations(company_name: str, fiscal_year: int) -> List[str]:
    """Return any textual annotations stored for a company & fiscal year."""
    cid = fetch_company_id(company_name)
    yid = fetch_year_id(fiscal_year)
    rows = _query_db(
        """
        SELECT note_text
        FROM metric_annotations AS m
        JOIN option_pricing AS op ON op.pricing_id = m.pricing_id
        WHERE op.company_id = ? AND op.year_id = ?;
        """,
        (cid, yid),
    )
    return [r[0] for r in rows]


def compute_company_average(company_name: str, start_year: int, end_year: int) -> float:
    """Average fair-value-per-option for *company_name* between two years (inclusive)."""
    cid = fetch_company_id(company_name)
    years_rows = _query_db(
        "SELECT year_id FROM years WHERE fiscal_year BETWEEN ? AND ?;", (start_year, end_year)
    )
    year_ids = [r[0] for r in years_rows]
    if not year_ids:
        raise ValueError("No overlapping fiscal years in requested range.")

    placeholders = ", ".join(["?"] * len(year_ids))
    query = (
        f"SELECT AVG(fair_value_per_option) FROM option_pricing "
        f"WHERE company_id = ? AND year_id IN ({placeholders});"
    )
    rows = _query_db(query, (cid, *year_ids))
    return rows[0][0] if rows else None
