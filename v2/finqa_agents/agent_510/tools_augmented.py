import sqlite3
from typing import List, Optional

"""
An *augmented* collection of finance-domain helper tools that sit on top of the
SQLite database produced by `synthetic_db_generator_augmented.py`.
The tools are intentionally fine-grained so that answering questions typically
requires combining multiple calls rather than relying on one monolithic helper.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper – always open DB read-only so that tools cannot mutate data.
# ---------------------------------------------------------------------------

def _get_connection(path: str = DB_PATH):
    """Return a read-only sqlite3 connection to the synthetic finance DB."""
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Core informational tools
# ---------------------------------------------------------------------------

def list_company_names() -> List[str]:
    """Return a list with the names of all companies stored in the DB."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM companies ORDER BY name;")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_company_id(company_name: str) -> Optional[int]:
    """Map a human company name to its internal numerical identifier.

    Example:
        get_company_id("ACME Rail") -> 1
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM companies WHERE name = ?;", (company_name,))
        row = cur.fetchone()
    return None if row is None else int(row[0])


def get_cash_flow_component_millions(company_id: int, year: int, component: str) -> Optional[float]:
    """Fetch the magnitude (in millions USD) of a specific cash-flow component.

    The *component* argument must equal one of
        – "operating_activities"
        – "investing_activities"
        – "dividends_paid"
    The figure is stored as a positive magnitude even for cash *outflows*.
    """
    allowed = {"operating_activities", "investing_activities", "dividends_paid"}
    if component not in allowed:
        raise ValueError(f"component must be one of {allowed}")
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_millions FROM cash_flow_components
            WHERE company_id = ? AND year = ? AND component = ?;
            """,
            (company_id, year, component),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])


def get_planned_capital_investment_billions(company_id: int, year: int) -> Optional[float]:
    """Return planned capital investment for *company_id* in the given year (billions)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT planned_investment_billions FROM planned_capital_investments
            WHERE company_id = ? AND year = ?;
            """,
            (company_id, year),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])

# ---------------------------------------------------------------------------
# Numeric helper tools – keep them small so that agents must chain calls.
# ---------------------------------------------------------------------------

def compute_free_cash_flow_millions(operating_mil: float, investing_mil: float, dividends_mil: float) -> float:
    """Return free cash flow (in millions) given its components.

    Formula:  FCF = operating – investing – dividends
    The two latter inputs are assumed magnitudes of *outflows*.
    """
    return operating_mil - investing_mil - dividends_mil


def convert_millions_to_billions(amount_millions: float) -> float:
    """Unit conversion helper (1 billion = 1 000 million)."""
    return amount_millions / 1_000.0


def calculate_percentage(numerator: float, denominator: float) -> float:
    """Compute (numerator / denominator) × 100 as a float."""
    if denominator == 0:
        raise ValueError("Denominator cannot be zero when calculating percentage.")
    return (numerator / denominator) * 100.0

# ---------------------------------------------------------------------------
# Distractor / enrichment tools (not required for the correct plan)
# ---------------------------------------------------------------------------

def get_average_operating_cash_flow(company_id: int, start_year: int, end_year: int) -> Optional[float]:
    """Return the average operating cash flow (millions USD) across a range of years."""
    if start_year > end_year:
        start_year, end_year = end_year, start_year  # swap
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT AVG(amount_millions) FROM cash_flow_components
            WHERE company_id = ? AND year BETWEEN ? AND ? AND component = 'operating_activities';
            """,
            (company_id, start_year, end_year),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0]) if row[0] is not None else None

# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

TOOLS = [
    list_company_names,
    get_company_id,
    get_cash_flow_component_millions,
    get_planned_capital_investment_billions,
    compute_free_cash_flow_millions,
    convert_millions_to_billions,
    calculate_percentage,
    # Distractor
    get_average_operating_cash_flow,
]
