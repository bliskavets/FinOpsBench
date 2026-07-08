import sqlite3
from pathlib import Path
from typing import List, Dict, Optional

DB_PATH = Path("synthetic_finance.db")  # default location created by synthetic_db_generator.py

###############################################################################
# Helper – internal use only (NOT exposed as a tool)
###############################################################################

def _open_db(path: Path = DB_PATH) -> sqlite3.Connection:
    if not path.exists():
        raise FileNotFoundError(
            "SQLite database not found. Expected it to be generated beforehand at: "
            f"{path.resolve()}"
        )
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn

###############################################################################
# TOOLS – the functions below are meant to be called by the agent.
###############################################################################

def list_acquisitions() -> List[str]:
    """Return the list of acquisition names available in the finance database."""
    with _open_db() as conn:
        cur = conn.execute("SELECT name FROM acquisitions ORDER BY name ASC;")
        return [row[0] for row in cur.fetchall()]


def get_total_intangible_value(acquisition_name: str) -> float:
    """Return the total value (in millions USD) of intangible assets acquired in the specified acquisition.

    Parameters
    ----------
    acquisition_name : str
        Exact name of the acquisition as returned by `list_acquisitions()`.
    """
    with _open_db() as conn:
        cur = conn.execute(
            """
            SELECT total_intangibles
            FROM acquisitions
            WHERE LOWER(name) = LOWER(?)
            LIMIT 1;
            """,
            (acquisition_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Acquisition '{acquisition_name}' not found in database.")
        return float(row[0])


def get_intangible_categories(acquisition_name: str) -> List[str]:
    """Return the list of intangible asset category names for the given acquisition."""
    with _open_db() as conn:
        cur = conn.execute(
            """
            SELECT ia.asset_type
            FROM intangible_assets ia
            JOIN acquisitions a ON a.id = ia.acquisition_id
            WHERE LOWER(a.name) = LOWER(?)
            ORDER BY ia.asset_type ASC;
            """,
            (acquisition_name,),
        )
        rows = cur.fetchall()
        if not rows:
            raise ValueError(
                f"No intangible assets found for acquisition '{acquisition_name}'."
            )
        return [row[0] for row in rows]


def get_intangible_value(acquisition_name: str, category: str) -> float:
    """Return the monetary value (in millions USD) of an intangible asset category for a given acquisition.

    If the category does not exist for the acquisition a ValueError is raised.
    """
    with _open_db() as conn:
        cur = conn.execute(
            """
            SELECT ia.value_millions
            FROM intangible_assets ia
            JOIN acquisitions a ON a.id = ia.acquisition_id
            WHERE LOWER(a.name) = LOWER(?) AND LOWER(ia.asset_type) = LOWER(?)
            LIMIT 1;
            """,
            (acquisition_name, category),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Category '{category}' not found for acquisition '{acquisition_name}'."
            )
        return float(row[0])

###############################################################################
# __all__ so that only the official tools are exposed when doing * imports
###############################################################################

__all__ = [
    "list_acquisitions",
    "get_total_intangible_value",
    "get_intangible_categories",
    "get_intangible_value",
]
