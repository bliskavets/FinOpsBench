import sqlite3
from typing import List, Union

# Path to the augmented SQLite database that is built by
# `synthetic_db_generator_augmented.py`.  The tests and the agent loader
# expect the file to sit in the CWD under this very name.
DB_PATH = "synthetic_finance_augmented.db"

######################################################################
# Low-level helpers (NOT exposed as tools – keep the agent at arm’s   #
# length so that it has to compose several abstractions).             #
######################################################################

def _get_connection() -> sqlite3.Connection:  # pragma: no cover
    """Return a *new* SQLite connection to the augmented DB."""
    return sqlite3.connect(DB_PATH)


def _series_id_from_alias(alias: str) -> Union[int, None]:
    """Translate a *case-insensitive* alias into the canonical *series.id*.

    Returns None if the alias cannot be resolved.
    """
    alias_lc = alias.strip().lower()
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT series_id
              FROM series_alias
             WHERE alias_name = ?
            """,
            (alias_lc,),
        )
        row = cur.fetchone()
        if row:
            return int(row[0])

        # Fall back: maybe the caller passed the *official* name already.
        cur.execute(
            """
            SELECT id
              FROM series
             WHERE lower(official_name) = ?
            """,
            (alias_lc,),
        )
        row = cur.fetchone()
        return int(row[0]) if row else None
    finally:
        conn.close()


def _official_name_from_id(series_id: int) -> str:
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT official_name FROM series WHERE id = ?", (series_id,))
        row = cur.fetchone()
        if not row:
            raise ValueError(f"Unknown series_id {series_id} in database.")
        return str(row[0])
    finally:
        conn.close()


def _annual_return_internal(series_id: int, year: int) -> Union[float, None]:
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT return_value
              FROM annual_returns
             WHERE series_id = ?
               AND year       = ?
            """,
            (series_id, year),
        )
        row = cur.fetchone()
        return float(row[0]) if row else None
    finally:
        conn.close()

######################################################################
# ----------------------------  TOOLS  ----------------------------- #
######################################################################


def resolve_alias_to_official(alias_name: str) -> str:
    """Return the *official* series name that corresponds to *alias_name*.

    The lookup is case-insensitive and will raise *ValueError* if the alias
    cannot be resolved.
    """
    series_id = _series_id_from_alias(alias_name)
    if series_id is None:
        raise ValueError(f"Alias '{alias_name}' cannot be resolved to a known series.")
    return _official_name_from_id(series_id)


def list_all_series() -> List[str]:
    """Return a list of all *official* series names present in the DB.
    Primarily useful for exploration – *not* required to solve the task.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT official_name FROM series ORDER BY official_name ASC;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_annual_return_for_official(official_name: str, year: int) -> float:
    """Return the cumulative total shareholder return for *official_name* in *year*.

    The function expects the *canonical* name (e.g. "Apple Inc.").  To work
    with aliases, call `resolve_alias_to_official()` first.
    """
    sid = _series_id_from_alias(official_name)  # accepts official names, too
    if sid is None:
        raise ValueError(f"Unknown series: '{official_name}'.")
    value = _annual_return_internal(sid, year)
    if value is None:
        raise ValueError(f"No annual return stored for '{official_name}' in {year}.")
    return value


def calculate_difference_between_official(
    first_official_name: str, second_official_name: str, year: int
) -> float:
    """Compute *first – second* cumulative return difference for *year*.

    A positive value means that *first_official_name* out-performed
    *second_official_name*.
    """
    first_val = get_annual_return_for_official(first_official_name, year)
    second_val = get_annual_return_for_official(second_official_name, year)
    return first_val - second_val

# -----------------------  Distraction tools  ----------------------- #


def get_monthly_return_for_official(official_name: str, year: int, month: int) -> float:
    """Return the *monthly* TSR figure for *official_name*.

    This information is *not* required for the target question, but having it
    available in the toolset makes the environment noisier and therefore
    harder for the agent.
    """
    if not (1 <= month <= 12):
        raise ValueError("month must be between 1 and 12 (inclusive)")
    sid = _series_id_from_alias(official_name)
    if sid is None:
        raise ValueError(f"Unknown series '{official_name}'.")

    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT return_value
              FROM monthly_returns
             WHERE series_id = ?
               AND year       = ?
               AND month      = ?
            """,
            (sid, year, month),
        )
        row = cur.fetchone()
        if not row:
            raise ValueError(
                f"No monthly return found for '{official_name}' in {year}-{month:02d}."
            )
        return float(row[0])
    finally:
        conn.close()

__all__ = [
    "resolve_alias_to_official",
    "list_all_series",
    "get_annual_return_for_official",
    "calculate_difference_between_official",
    "get_monthly_return_for_official",
]