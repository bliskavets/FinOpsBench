import sqlite3
from pathlib import Path
from typing import List, Union, Tuple

# ---------------------------------------------------------------------------
# Location of the **augmented** SQLite database
# ---------------------------------------------------------------------------
DEFAULT_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper – open DB read-only so tools cannot mutate state
# ---------------------------------------------------------------------------

def _connect_ro(db_path: Union[str, Path] = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Return a read-only connection to the SQLite DB."""
    uri = f"file:{Path(db_path).absolute()}?mode=ro"
    return sqlite3.connect(uri, uri=True)

# ===========================================================================
#                               PUBLIC TOOLS
# These functions are surfaced to the language agent.  Each has a concise
# human-readable docstring that describes *exactly* what the tool returns.
# ===========================================================================

# ┌─────────────────────────────────────────────────────────────────────────┐
# │  Company discovery / lookup                                            │
# └─────────────────────────────────────────────────────────────────────────┘

def list_available_companies(db_path: Union[str, Path] = DEFAULT_DB_PATH) -> List[str]:
    """Return an alphabetically-sorted list of all company names present in the DB."""
    with _connect_ro(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM company ORDER BY name;")
        return [r[0] for r in cur.fetchall()]

def get_company_id(company_name: str, db_path: Union[str, Path] = DEFAULT_DB_PATH) -> int:
    """Return the internal `company_id` that corresponds to *company_name*."""
    with _connect_ro(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT company_id FROM company WHERE name = ?;", (company_name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Company '{company_name}' not found in the database.")
        return int(row[0])

# ───────────────────────────────────────────────────────────────────────────
# Metric catalogue helpers
# ───────────────────────────────────────────────────────────────────────────

def list_metric_codes(db_path: Union[str, Path] = DEFAULT_DB_PATH) -> List[str]:
    """Return all financial metric *codes* available (e.g., 'net_revenue')."""
    with _connect_ro(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT code FROM metric ORDER BY code;")
        return [r[0] for r in cur.fetchall()]

def get_metric_id(metric_code: str, db_path: Union[str, Path] = DEFAULT_DB_PATH) -> int:
    """Return the internal `metric_id` for a given *metric_code*."""
    with _connect_ro(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT metric_id FROM metric WHERE code = ?;", (metric_code,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Metric code '{metric_code}' not found in the database.")
        return int(row[0])

# ───────────────────────────────────────────────────────────────────────────
# Fact table access
# ───────────────────────────────────────────────────────────────────────────

def get_financial_value(company_id: int, metric_id: int, year: int,
                        db_path: Union[str, Path] = DEFAULT_DB_PATH) -> float:
    """Return the numeric *value* (in millions of USD) for a given (company, year, metric)."""
    with _connect_ro(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value
              FROM financial_fact
             WHERE company_id  = ?
               AND metric_id   = ?
               AND fiscal_year = ?;
            """,
            (company_id, metric_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No data for company_id={company_id}, metric_id={metric_id}, year={year}.")
        return float(row[0])


def list_years_with_data(company_id: int, metric_id: int,
                         db_path: Union[str, Path] = DEFAULT_DB_PATH) -> List[int]:
    """Return the fiscal years for which **any** value exists for (company, metric)."""
    with _connect_ro(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT fiscal_year
              FROM financial_fact
             WHERE company_id = ? AND metric_id = ?
             ORDER BY fiscal_year;
            """,
            (company_id, metric_id),
        )
        return [int(r[0]) for r in cur.fetchall()]

# ───────────────────────────────────────────────────────────────────────────
# Utility math helper
# ───────────────────────────────────────────────────────────────────────────

def compute_absolute_percent_change(old_value: float, new_value: float) -> float:
    """Return |new − old| / old × 100 rounded to one decimal place."""
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from a baseline of 0.")
    pct = abs((new_value - old_value) / old_value * 100)
    return round(pct, 1)

# ───────────────────────────────────────────────────────────────────────────
# *Distractor* helper (not needed to answer the question but may look useful)
# ───────────────────────────────────────────────────────────────────────────

def get_random_financial_quote(company_name: str) -> str:
    """Return a random tongue-in-cheek quote about the provided company.

    This function is **irrelevant** for answering the task but can serve as a
    red herring for less disciplined agents.
    """
    quotes = [
        f"Analysts remain cautiously optimistic about {company_name} amidst market volatility.",
        f"{company_name} continues to outpace regional peers in sustainable initiatives.",
        f"Rumours about {company_name}'s strategic pivot circulate on the trading floor."
    ]
    # Deterministic pick so tests are reproducible (index 0)
    return quotes[0]