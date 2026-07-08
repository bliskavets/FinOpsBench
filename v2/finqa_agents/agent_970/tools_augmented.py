import sqlite3
from pathlib import Path
from typing import List, Dict, Any

"""Tools for the *augmented* synthetic-finance database.
Each public function below is meant to be callable by an LLM agent.  They are
thin, human-readable abstractions on top of the underlying SQLite schema that
was created by ``synthetic_db_generator_augmented.py``.

A few extra (distractor) helpers are exposed so the agent is not told directly
which path leads to the final answer.  Only a subset of these tools is actually
required to solve the task (percentage of customer-relationship intangibles).
"""

###############################################################################
# Internal helper – NOT exposed as a tool
###############################################################################

DB_PATH = Path("synthetic_finance.db")


def _open_db(path: Path = DB_PATH) -> sqlite3.Connection:
    if not path.exists():
        raise FileNotFoundError(
            "SQLite database not found. Run the generator first: synthetic_db_generator_augmented.py"
        )
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn

###############################################################################
# Core, task-relevant tools
###############################################################################

def list_acquisitions() -> List[str]:
    """Return the names of all acquisitions stored in the finance database."""
    with _open_db() as conn:
        cur = conn.execute("SELECT name FROM acquisitions ORDER BY name ASC;")
        return [row[0] for row in cur.fetchall()]


def get_intangible_categories(acquisition_name: str) -> List[str]:
    """Return the list of intangible-asset category names for *acquisition_name*."""
    sql = (
        """
        SELECT ac.name
        FROM intangible_asset_breakdown ib
        JOIN acquisitions a  ON a.id = ib.acquisition_id
        JOIN asset_categories ac ON ac.id = ib.category_id
        WHERE LOWER(a.name) = LOWER(?)
        ORDER BY ac.name ASC;
        """
    )
    with _open_db() as conn:
        rows = conn.execute(sql, (acquisition_name,)).fetchall()
        if not rows:
            raise ValueError(f"Acquisition '{acquisition_name}' has no intangible breakdown recorded.")
        return [row[0] for row in rows]


def get_intangible_value(acquisition_name: str, category_name: str) -> float:
    """Return the monetary value (in millions USD) for *category_name* within *acquisition_name*."""
    sql = (
        """
        SELECT ib.value_millions
        FROM intangible_asset_breakdown ib
        JOIN acquisitions a  ON a.id = ib.acquisition_id
        JOIN asset_categories ac ON ac.id = ib.category_id
        WHERE LOWER(a.name) = LOWER(?) AND LOWER(ac.name) = LOWER(?)
        LIMIT 1;
        """
    )
    with _open_db() as conn:
        row = conn.execute(sql, (acquisition_name, category_name)).fetchone()
        if row is None:
            raise ValueError(
                f"Category '{category_name}' not found for acquisition '{acquisition_name}'."
            )
        return float(row[0])


def get_total_intangible_value(acquisition_name: str) -> float:
    """Return the total intangible-asset value (in millions USD) for *acquisition_name*."""
    sql = (
        """
        SELECT s.total_intangibles_millions
        FROM intangible_assets_summary s
        JOIN acquisitions a ON a.id = s.acquisition_id
        WHERE LOWER(a.name) = LOWER(?)
        LIMIT 1;
        """
    )
    with _open_db() as conn:
        row = conn.execute(sql, (acquisition_name,)).fetchone()
        if row is None:
            raise ValueError(f"No intangible summary for acquisition '{acquisition_name}'.")
        return float(row[0])

###############################################################################
# Distractor / ancillary tools (NOT required to answer the question)
###############################################################################

def get_acquisition_purchase_price(acquisition_name: str) -> float:
    """Return the total purchase price (in millions USD) that was paid for an acquisition."""
    with _open_db() as conn:
        row = conn.execute(
            "SELECT purchase_price_millions FROM acquisitions WHERE LOWER(name) = LOWER(?) LIMIT 1;",
            (acquisition_name,),
        ).fetchone()
        if row is None:
            raise ValueError(f"Acquisition '{acquisition_name}' not found.")
        return float(row[0])


def list_cost_components(acquisition_name: str) -> List[Dict[str, Any]]:
    """Return a list of cost components (type & amount) recorded for *acquisition_name*."""
    sql = (
        """
        SELECT c.cost_type, c.amount_millions
        FROM acquisition_cost_components c
        JOIN acquisitions a ON a.id = c.acquisition_id
        WHERE LOWER(a.name) = LOWER(?);
        """
    )
    with _open_db() as conn:
        rows = conn.execute(sql, (acquisition_name,)).fetchall()
        return [dict(cost_type=row[0], amount_millions=float(row[1])) for row in rows]


def list_escrow_accounts(acquisition_name: str) -> List[Dict[str, Any]]:
    """Return escrow account details (holder, amount, release year) for *acquisition_name*."""
    sql = (
        """
        SELECT e.escrow_holder, e.amount_millions, e.release_year
        FROM escrow_accounts e
        JOIN acquisitions a ON a.id = e.acquisition_id
        WHERE LOWER(a.name) = LOWER(?);
        """
    )
    with _open_db() as conn:
        rows = conn.execute(sql, (acquisition_name,)).fetchall()
        return [
            dict(escrow_holder=row[0], amount_millions=float(row[1]), release_year=int(row[2]))
            for row in rows
        ]

###############################################################################
# Public interface
###############################################################################

__all__ = [
    # Core tools
    "list_acquisitions",
    "get_intangible_categories",
    "get_intangible_value",
    "get_total_intangible_value",
    # Distractors
    "get_acquisition_purchase_price",
    "list_cost_components",
    "list_escrow_accounts",
]