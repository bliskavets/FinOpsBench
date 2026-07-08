import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Connection helper
# ---------------------------------------------------------------------------

DEFAULT_DB_PATH = Path("synthetic_finance.db")


def _ro_conn(db_path: Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Open the SQLite database *read-only* via URI mode."""
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Public tool abstractions (v2 – augmented)
# ---------------------------------------------------------------------------


def list_space_types(db_path: Path = DEFAULT_DB_PATH) -> List[str]:
    """Return all lease space-type names that exist in the database, sorted A→Z."""
    with _ro_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM space_types ORDER BY name ASC")
        return [row[0] for row in cur.fetchall()]


def get_policy_codes_by_space(space_type: str, db_path: Path = DEFAULT_DB_PATH) -> List[str]:
    """Given a *space_type* name (e.g. "retail"), return the list of policy codes linked to it.
    In the current data set every space type maps to exactly one policy, but
    callers should not rely on that implementation detail.
    """
    with _ro_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT lp.code
              FROM space_types st
              JOIN space_policy_mapping spm ON spm.space_type_id = st.id
              JOIN lease_policies lp       ON lp.id = spm.policy_id
             WHERE LOWER(st.name) = LOWER(?)
            ORDER BY lp.code
            """,
            (space_type,),
        )
        return [row[0] for row in cur.fetchall()]


def get_min_max_lease_years_for_policy(policy_code: str, db_path: Path = DEFAULT_DB_PATH) -> Tuple[int, int]:
    """Return (min_years, max_years) for a given *policy_code* such as "STD_RETL_2007"."""
    with _ro_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT min_years, max_years
              FROM lease_policy_terms lpt
              JOIN lease_policies lp ON lp.id = lpt.policy_id
             WHERE LOWER(lp.code) = LOWER(?);
            """,
            (policy_code,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No lease term information found for policy '{policy_code}'.")
        return int(row[0]), int(row[1])

# ---------------------------------------------------------------------------
# Supplementary / distractor helpers (not needed to reach the answer)
# ---------------------------------------------------------------------------


def get_renewal_range(policy_code: str, db_path: Path = DEFAULT_DB_PATH) -> Optional[Tuple[int, int]]:
    """Return the (min_extra, max_extra) renewal years for *policy_code* or None if absent."""
    with _ro_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT min_extra, max_extra
              FROM lease_renewal_options lro
              JOIN lease_policies lp ON lp.id = lro.policy_id
             WHERE LOWER(lp.code) = LOWER(?)
            """,
            (policy_code,),
        )
        row = cur.fetchone()
        return (int(row[0]), int(row[1])) if row else None


def list_policy_codes(db_path: Path = DEFAULT_DB_PATH) -> List[str]:
    """Return every policy code in the system (distractor helper)."""
    with _ro_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT code FROM lease_policies ORDER BY code")
        return [r[0] for r in cur.fetchall()]


def get_financial_narrative(year: int, db_path: Path = DEFAULT_DB_PATH) -> Optional[str]:
    """Return the narrative text stored for *year*, if any (pure noise)."""
    with _ro_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT narrative FROM fake_financials WHERE report_year = ?", (year,))
        row = cur.fetchone()
        return row[0] if row else None