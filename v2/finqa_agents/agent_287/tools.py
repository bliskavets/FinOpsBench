import sqlite3
from typing import List
import os

# Path to the synthetic database.  All tools will use the same file.
DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")

# ---------- Internal helpers (not exposed as tools) ----------- #

def _fetch_single_value(acq_name: str, category: str) -> float:
    """Return the amount for one (acquisition, category) pair.
    This is an internal helper that wraps the SQL interaction so that the
    public tool-functions stay very small and focused.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT aa.amount
        FROM acquisition_assets aa
        JOIN acquisitions a ON a.id = aa.acquisition_id
        WHERE LOWER(a.target_name) = LOWER(?)
          AND LOWER(aa.category) = LOWER(?)
        """,
        (acq_name, category),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No amount found for acquisition '{acq_name}' and category '{category}'."
        )
    return float(row[0])

# ---------------- Exposed tools ------------------------------- #

def list_acquisitions() -> List[str]:
    """Return the names of all acquisitions stored in the finance database."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT target_name FROM acquisitions ORDER BY target_name")
    names = [r[0] for r in cur.fetchall()]
    conn.close()
    return names


def get_total_identifiable_net_assets(acquisition_name: str) -> float:
    """Return the total identifiable net assets (in thousands USD) for a given acquisition."""
    return _fetch_single_value(acquisition_name, "total_identifiable_net_assets")


def get_identified_intangible_assets(acquisition_name: str) -> float:
    """Return the identified intangible assets (in thousands USD) for a given acquisition."""
    return _fetch_single_value(acquisition_name, "identified_intangible_assets")


def get_goodwill(acquisition_name: str) -> float:
    """Return the goodwill (in thousands USD) for a given acquisition."""
    return _fetch_single_value(acquisition_name, "goodwill")


# What the module exports when imported via `from tools import *`
__all__ = [
    "list_acquisitions",
    "get_total_identifiable_net_assets",
    "get_identified_intangible_assets",
    "get_goodwill",
]