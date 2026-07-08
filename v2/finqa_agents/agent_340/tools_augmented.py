import sqlite3
from typing import List, Tuple

"""
Augmented tools layer exposing **selected** capabilities over the synthetic_finance.db
produced by synthetic_db_generator_augmented.py.

The goal of this module is to provide building-blocks that, when chained, allow an
agent to recover the cumulative total return of Apple Inc. between two fiscal year-end
measurement dates – while not granting unrestricted/raw SQL access.  A handful of
extra helper utilities is also exposed so that the search space for the agent
contains plausible distractions (e.g., multiple metric types, multiple companies),
thereby increasing reasoning complexity.
"""

DB_PATH = "synthetic_finance.db"  # default location

# ---------------------------------------------------------------------------
#   INTERNAL HELPERS (NOT EXPOSED TO THE AGENT)
# ---------------------------------------------------------------------------

def _query(sql: str, params: Tuple = ()) -> List[Tuple]:
    """Run a read-only query against the SQLite db and return all rows."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(sql, params)
        return cur.fetchall()


def _get_company_id_exact(name: str):
    row = _query("SELECT id FROM companies WHERE lower(name) = lower(?)", (name,))
    return row[0][0] if row else None

# ---------------------------------------------------------------------------
#   PUBLIC TOOLS (AVAILABLE TO THE AGENT)
# ---------------------------------------------------------------------------


def find_companies_by_keyword(keyword: str) -> List[str]:
    """Return a list of company/index names that **contain** the provided keyword.

    Case-insensitive containment check.  Useful when the exact legal name is not
    already known.
    """
    rows = _query(
        "SELECT name FROM companies WHERE lower(name) LIKE '%' || lower(?) || '%' ORDER BY name",
        (keyword,),
    )
    return [r[0] for r in rows]


def list_metric_types(company_name: str) -> List[str]:
    """List all metric types recorded for the given company (e.g., cumulative_total)."""
    company_id = _get_company_id_exact(company_name)
    if company_id is None:
        return []
    rows = _query(
        "SELECT DISTINCT metric_type FROM returns WHERE company_id = ? ORDER BY metric_type",
        (company_id,),
    )
    return [r[0] for r in rows]


def list_measurement_dates(company_name: str, metric_type: str) -> List[str]:
    """Return all measurement date ISO strings for which the specific metric is available."""
    company_id = _get_company_id_exact(company_name)
    if company_id is None:
        return []
    rows = _query(
        """
        SELECT md.date_iso
        FROM returns AS r
        JOIN measurement_dates AS md ON md.id = r.date_id
        WHERE r.company_id = ? AND r.metric_type = ?
        ORDER BY md.date_iso
        """,
        (company_id, metric_type),
    )
    return [r[0] for r in rows]


def get_metric_value(company_name: str, metric_type: str, date_iso: str) -> float:
    """Retrieve the numeric value for a given metric on a specific date."""
    company_id = _get_company_id_exact(company_name)
    if company_id is None:
        raise ValueError(f"Company '{company_name}' not found in database.")
    rows = _query(
        """
        SELECT r.value
        FROM returns AS r
        JOIN measurement_dates AS md ON md.id = r.date_id
        WHERE r.company_id = ? AND r.metric_type = ? AND md.date_iso = ?
        """,
        (company_id, metric_type, date_iso),
    )
    if not rows:
        raise ValueError(
            f"No '{metric_type}' data for {company_name} on {date_iso}."
        )
    return float(rows[0][0])


def calculate_difference(first_value: float, second_value: float) -> float:
    """Plain arithmetic helper returning `second_value - first_value`."""
    return second_value - first_value


# -------------------  ADDITIONAL (NON-ESSENTIAL) TOOLS --------------------


def calculate_percentage_return(initial_value: float, final_value: float) -> float:
    """Return percentage change between two numbers.  (Possible distraction.)"""
    if initial_value == 0:
        raise ValueError("Initial value cannot be zero when computing percentage return.")
    return (final_value - initial_value) / initial_value * 100.0
