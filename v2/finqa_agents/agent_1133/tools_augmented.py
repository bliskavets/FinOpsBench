import sqlite3
from pathlib import Path
from typing import List, Tuple, Dict, Any

# ---------------------------------------------------------------------------
#  CONFIGURATION
# ---------------------------------------------------------------------------
#  The augmented database generator stores its output next to this file under
#  the canonical name ``synthetic_finance.db``.  We hard-code the default path
#  yet keep the argument explicit so that unit-tests may point to an alternate
#  location if they wish.
# ---------------------------------------------------------------------------

DB_FILE = Path(__file__).with_name("synthetic_finance.db")


# ---------------------------------------------------------------------------
#  INTERNAL HELPERS (not exposed to the agent)
# ---------------------------------------------------------------------------

def _connect(db_path: Path = DB_FILE) -> sqlite3.Connection:
    """Open a read-only SQLite connection (raises if the file is missing)."""
    uri = f"file:{db_path.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _fetchall(sql: str, params: Tuple[Any, ...] = ()) -> List[Tuple]:
    """Utility wrapper around *SELECT* statements."""
    with _connect() as conn:
        cur = conn.execute(sql, params)
        return cur.fetchall()


def _fetchone(sql: str, params: Tuple[Any, ...] = ()) -> Tuple:
    row = _fetchall(sql, params)
    return row[0] if row else None


def _category_id(label: str) -> int:
    row = _fetchone("SELECT id FROM asset_categories WHERE LOWER(label)=LOWER(?);", (label,))
    if row is None:
        raise ValueError(f"Asset-category '{label}' not found in DB.")
    return row[0]


def _company_id(name: str) -> int:
    row = _fetchone("SELECT id FROM companies WHERE LOWER(name)=LOWER(?);", (name,))
    if row is None:
        raise ValueError(f"Company '{name}' not recognised.")
    return row[0]


# ---------------------------------------------------------------------------
#  TOOLS EXPOSED TO THE AGENT
# ---------------------------------------------------------------------------


def list_companies(db_path: Path = DB_FILE) -> List[str]:
    """Return the names of all companies stored in the database, alphabetically
    sorted."""
    return [row[0] for row in _fetchall("SELECT name FROM companies ORDER BY name;")]


def list_periods_for_company(company_name: str, db_path: Path = DB_FILE) -> List[str]:
    """List every unique *period_label* that exists for *company_name* (sorted)."""
    cid = _company_id(company_name)
    return [row[0] for row in _fetchall(
        """
        SELECT DISTINCT period_label
        FROM investments
        WHERE company_id = ?
        ORDER BY period_label
        ;
        """,
        (cid,),
    )]


def list_asset_categories(db_path: Path = DB_FILE) -> List[str]:
    """Return all asset-category labels (alphabetic order)."""
    return [row[0] for row in _fetchall("SELECT label FROM asset_categories ORDER BY label;")]


def get_investment_amount(company_name: str, period_label: str, category_label: str, db_path: Path = DB_FILE) -> int:
    """Return the *amount* (int, thousands USD) recorded for the specified tuple
    *(company, period, category)*.  Case-insensitive for all text arguments.
    Raises *ValueError* if the combination is absent."""
    cid = _company_id(company_name)
    cat_id = _category_id(category_label)

    row = _fetchone(
        """
        SELECT amount
        FROM investments
        WHERE company_id = ? AND period_label = ? AND asset_category = ?
        ;
        """,
        (cid, period_label, cat_id),
    )
    if row is None:
        raise ValueError(
            f"No investment found for ({company_name!r}, {period_label!r}, {category_label!r})."
        )
    return row[0]


def compute_total_investments(company_name: str, period_label: str, db_path: Path = DB_FILE) -> int:
    """Return the figure stored under the explicit category 'total real estate investments'.
    Convenience wrapper around *get_investment_amount()* because that row already
    represents the denominator in the problem statement."""
    return get_investment_amount(company_name, period_label, "total real estate investments", db_path=db_path)


def list_audit_adjustments(company_name: str, period_label: str, db_path: Path = DB_FILE) -> List[int]:
    """(Distractor) Return every audit-adjustment amount recorded for investments
    belonging to *(company, period)*, in the same order as retrieved from the DB.

    NOTE – The adjustments **have no impact** on the value asked in the target
    question; they merely introduce additional data the agent may inspect."""
    cid = _company_id(company_name)
    rows = _fetchall(
        """
        SELECT at.adjustment
        FROM audit_trail at
        JOIN investments i ON i.id = at.investment_id
        WHERE i.company_id = ? AND i.period_label = ?
        ORDER BY at.id;
        """,
        (cid, period_label),
    )
    return [r[0] for r in rows]


def format_percentage(numerator: int, denominator: int, decimal_places: int = 1) -> str:
    """Utility identical to the one found in the minimalist toolset.
    Returns *numerator / denominator* in human-readable percentage form."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing a percentage.")
    pct = (numerator / denominator) * 100
    return f"{pct:.{decimal_places}f}%"