"""tools_augmented.py
---------------------------------------------------------------------
Higher-level helper functions ("tools") built on top of the *augmented*
synthetic finance database produced by `synthetic_db_generator_augmented.py`.
The database schema is more normalised and contains considerable
irrelevant noise.  To keep the task solvable yet multi-hop, the tools
are intentionally granular: an agent must chain several calls to reach
the final answer.  A handful of decoy utilities are also exposed – they
return truthful data but are not needed for the target question.
---------------------------------------------------------------------
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional, List, Tuple

# ------------------------------------------------------------------
# Internal helpers (not for agent usage)
# ------------------------------------------------------------------
_DB_PATH = Path(__file__).with_name("synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the augmented database."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "Synthetic database not found. Run the augmented generator first."  # noqa: E501
        )
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# ==================================================================
# Core – commitment navigation tools (needed for the correct plan)
# ==================================================================

def find_company_id(company_name: str) -> Optional[int]:
    """Return the internal database ID for a given company name (case-insensitive)."""
    query = "SELECT id FROM companies WHERE lower(name)=lower(?) LIMIT 1;"
    with _get_connection() as conn:
        row = conn.execute(query, (company_name,)).fetchone()
        return row[0] if row else None


def list_commitment_types_for_company(company_id: int) -> List[str]:
    """List commitment *descriptions* available for the given company ID."""
    query = """
        SELECT description FROM commitment_types
         WHERE company_id = ?
         ORDER BY description;
    """
    with _get_connection() as conn:
        return [r[0] for r in conn.execute(query, (company_id,)).fetchall()]


def get_commitment_type_id(company_id: int, description: str) -> Optional[int]:
    """Translate (company_id, description) into the internal commitment_type_id."""
    query = """
        SELECT id FROM commitment_types
         WHERE company_id = ? AND lower(description)=lower(?)
         LIMIT 1;
    """
    with _get_connection() as conn:
        row = conn.execute(query, (company_id, description)).fetchone()
        return row[0] if row else None


def get_schedule_amount(commitment_type_id: int, fiscal_year: int) -> Optional[float]:
    """Return the scheduled amount (in millions) for a commitment_type_id & fiscal year."""
    query = """
        SELECT amount_millions FROM commitment_schedules
         WHERE commitment_type_id = ? AND fiscal_year = ?
         LIMIT 1;
    """
    with _get_connection() as conn:
        row = conn.execute(query, (commitment_type_id, fiscal_year)).fetchone()
        return row[0] if row else None


def total_commitment_amount(commitment_type_id: int) -> Optional[float]:
    """Return the *total* scheduled amount across *all* fiscal years for a commitment type."""
    query = "SELECT SUM(amount_millions) FROM commitment_schedules WHERE commitment_type_id = ?;"
    with _get_connection() as conn:
        row = conn.execute(query, (commitment_type_id,)).fetchone()
        return row[0] if row and row[0] is not None else None


# ==================================================================
# Supplemental / distractor tools (not needed for target answer)
# ==================================================================

def get_recent_credit_rating(company_name: str, agency: str = "S&P") -> Optional[str]:
    """Return the most recent credit rating for a company from a given agency."""
    query = """
        SELECT rating
          FROM rating_history rh
          JOIN companies c ON c.id = rh.company_id
         WHERE lower(c.name) = lower(?) AND lower(rh.agency) = lower(?)
         ORDER BY rh.as_of_date DESC
         LIMIT 1;
    """
    with _get_connection() as conn:
        row = conn.execute(query, (company_name, agency)).fetchone()
        return row[0] if row else None


def get_covenant_limit(company_name: str, covenant: str) -> Optional[str]:
    """Fetch the textual limit value for a specific covenant of a company."""
    query = """
        SELECT cl.limit_value
          FROM covenant_limits cl
          JOIN companies c ON c.id = cl.company_id
         WHERE lower(c.name) = lower(?) AND lower(cl.covenant) = lower(?)
         LIMIT 1;
    """
    with _get_connection() as conn:
        row = conn.execute(query, (company_name, covenant)).fetchone()
        return row[0] if row else None


# ==================================================================
# Convenience wrappers (could be helpful but not strictly necessary)
# ==================================================================

def list_all_companies() -> List[str]:
    """Return names of all companies stored in the database."""
    with _get_connection() as conn:
        return [r[0] for r in conn.execute("SELECT name FROM companies ORDER BY name;").fetchall()]


def describe_commitment_type(company_id: int, description: str) -> Optional[Tuple[int, List[int]]]:
    """Return commitment_type_id together with a sorted list of fiscal years with data."""
    ctid = get_commitment_type_id(company_id, description)
    if ctid is None:
        return None
    query = "SELECT DISTINCT fiscal_year FROM commitment_schedules WHERE commitment_type_id = ? ORDER BY fiscal_year;"
    with _get_connection() as conn:
        years = [r[0] for r in conn.execute(query, (ctid,)).fetchall()]
    return ctid, years
