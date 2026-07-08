import sqlite3
from pathlib import Path
from typing import List

"""Collection of high-level, *stateless* helper-functions ("tools") that an
agent can invoke in order to reason over the augmented synthetic finance
SQLite database.  None of the helpers expose raw SQL; instead they provide
human-oriented abstractions that can be combined in multiple hops.
"""

# ---------------------------------------------------------------------------
# Location of the augmented DB (created by synthetic_db_generator_augmented.py)
# ---------------------------------------------------------------------------
DB_PATH = Path(__file__).parent / "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Internal helper — open a **fresh** connection on every invocation so that the
# tools remain free of shared mutable state.
# ---------------------------------------------------------------------------

def _open_conn():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database '{DB_PATH.as_posix()}' not found. Run the DB generator first."
        )
    return sqlite3.connect(DB_PATH)


# ---------------------------------------------------------------------------
# Tool 1 – fuzzy text search over company *names* (not aliases).  Returns the
# internal identifiers that *start with* the provided text (case-insensitive).
# ---------------------------------------------------------------------------

def search_company_ids(name_fragment: str) -> List[int]:
    """Return a list of company_id values whose official *name* starts with the
    given text.  Matching is case-insensitive.  The list can be empty, in which
    case the caller must try alternative search terms.
    """
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id FROM companies
             WHERE LOWER(name) LIKE LOWER(?) || '%'
            """,
            (name_fragment.strip(),),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Tool 2 – resolve text *aliases* to company ids.  Aliases are stored in a
# separate table, therefore a second hop is required after the caller chooses
# between search_company_ids() and this helper.
# ---------------------------------------------------------------------------

def find_company_ids_by_alias(alias: str) -> List[int]:
    """Return company_id values that have the supplied alias (case-insensitive).
    Multiple companies may share an alias; the agent must subsequently dis-
    ambiguate.  If nothing matches, an empty list is returned.
    """
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT company_id FROM company_aliases
             WHERE LOWER(alias) = LOWER(?)
            """,
            (alias.strip(),),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Tool 3 – obtain the *official* company name once the numeric id is known.
# ---------------------------------------------------------------------------

def get_company_name(company_id: int) -> str:
    """Return the canonical company name for the given internal id."""
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM companies WHERE id = ?", (company_id,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No company with id={company_id} exists in DB")
        return row[0]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Tool 4 – look-up of period -> internal id mapping.  Because the DB stores
# period labels in a dedicated table, another hop is required before values can
# be fetched.
# ---------------------------------------------------------------------------

def get_period_id(period_label: str) -> int:
    """Return the numeric id for a textual period label such as '12/12'."""
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id FROM periods WHERE label = ?", (period_label,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown period label '{period_label}'.")
        return row[0]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Tool 5 – the actual shareholder index value, but it requires both ids that
# were obtained through previous hops.
# ---------------------------------------------------------------------------

def get_shareholder_index_value(company_id: int, period_id: int) -> float:
    """Return the reported cumulative index value for *one* company and period."""
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT index_value
              FROM shareholder_index_values
             WHERE company_id = ? AND period_id = ?
            """,
            (company_id, period_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No index value for company_id={company_id}, period_id={period_id}."
            )
        return row[0]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Tool 6 – numeric helper to convert the raw index (normalised to 100 at the
# starting year) into a *percentage* cumulative return.
# ---------------------------------------------------------------------------

def compute_percentage_return(final_index_value: float, base_index_value: float = 100.0) -> float:
    """Translate an index value into a percentage return.  For example an index
    of 157.38 relative to a base of 100 ⇒ 57.38 (percentage points).  No *100
    multiplier* is applied; the agent is expected to format the number as a
    percentage string if required.
    """
    return final_index_value - base_index_value


# ---------------------------------------------------------------------------
# Distractor helpers (may mislead a careless agent) – none of them are needed
# for the shortest correct path but they *are* plausible next steps.
# ---------------------------------------------------------------------------

def list_companies_in_sector(sector_name: str) -> List[str]:
    """Return *official* names of companies that belong to a given sector label
    (FinTech, Payments, IT Services, …).  Purely informational.
    """
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT name FROM companies WHERE LOWER(sector) = LOWER(?)",
            (sector_name.strip(),),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_average_index_value(period_label: str) -> float:
    """Return the *average* index value across *all* companies for the period –
    irrelevant for the asked question but tempting.
    """
    period_id = get_period_id(period_label)
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT AVG(index_value) FROM shareholder_index_values
             WHERE period_id = ?
            """,
            (period_id,),
        )
        return cur.fetchone()[0]
    finally:
        conn.close()
