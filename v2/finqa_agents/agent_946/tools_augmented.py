import sqlite3
from typing import List, Tuple, Optional, Dict, Any

"""
A richer collection of tools that sit on top of the *augmented* synthetic
finance database (`synthetic_finance.db`).  The intent is to expose several
abstractions an autonomous agent can chain together in order to compute the
required answer, while also providing some distracting capabilities that could
lead the agent down un-productive paths.

All tools open the database in read-only mode; they never mutate state.
"""

DB_PATH = "synthetic_finance.db"  # default location of augmented DB

###############################################################################
# Internal helper (not a tool)
###############################################################################

def _ro_conn() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the finance DB."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

###############################################################################
# Core tools that together allow multi-hop retrieval of the correct answer
###############################################################################

def find_entity_id(entity_name: str) -> Optional[int]:
    """
    Retrieve the unique identifier of a company / index given its *name*.

    Parameters
    ----------
    entity_name : str
        Full name of the entity (case-insensitive).  Example: "apple inc .".

    Returns
    -------
    int | None
        Internal numeric ID if found, otherwise None.
    """
    with _ro_conn() as con:
        cur = con.cursor()
        cur.execute("SELECT id FROM entities WHERE lower(name)=lower(?)", (entity_name,))
        row = cur.fetchone()
        return row[0] if row else None


def list_series_for_entity(entity_name: str, description_filter: Optional[str] = None) -> List[Tuple[int, str]]:
    """
    List all *investment series* attached to a given entity.

    Parameters
    ----------
    entity_name : str
        Name of the entity (case-insensitive).
    description_filter : str, optional
        If provided, only series whose *description* contains this substring
        (case-insensitive) will be returned.  Supplying "5Y" is a practical way
        to focus on five-year total-return series.

    Returns
    -------
    list[(series_id, description)]
    """
    with _ro_conn() as con:
        cur = con.cursor()
        sql = """
            SELECT s.id, s.description
            FROM investment_series s
            JOIN entities e ON e.id = s.entity_id
            WHERE lower(e.name)=lower(?)
        """
        params: List[Any] = [entity_name]
        if description_filter:
            sql += " AND lower(s.description) LIKE lower(?)"
            params.append(f"%{description_filter}%")
        cur.execute(sql, params)
        return cur.fetchall()


def get_series_snapshot_value(series_id: int, date_label: str) -> Optional[float]:
    """
    Fetch the *value* of an investment series for a particular `date_label`.

    Example `date_label`: "september2018".
    """
    with _ro_conn() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT value FROM snapshots
            WHERE series_id=? AND lower(date_label)=lower(?)
            """,
            (series_id, date_label),
        )
        row = cur.fetchone()
        return row[0] if row else None


def compute_percentage_change(start_value: float, end_value: float) -> float:
    """
    Compute percentage change between *start_value* and *end_value*.

    The result is the cumulative total return expressed in percent, e.g.
    (359-100)/100*100 = 259.
    """
    if start_value == 0:
        raise ValueError("start_value cannot be zero")
    return (end_value - start_value) / start_value * 100.0

###############################################################################
# Supplementary / distracting tools (not needed for the correct answer)
###############################################################################

def get_quarterly_dividends(entity_name: str, start_date: str, end_date: str) -> List[Tuple[str, float]]:
    """
    Return a list of (ex_date, amount) tuples representing dividend payments
    for `entity_name` between `start_date` and `end_date` (inclusive).

    The dates are strings in YYYY-MM-DD format.
    """
    with _ro_conn() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT d.ex_date, d.amount
            FROM dividends d
            JOIN entities e ON e.id = d.entity_id
            WHERE lower(e.name)=lower(?) AND d.ex_date BETWEEN ? AND ?
            ORDER BY d.ex_date
            """,
            (entity_name, start_date, end_date),
        )
        return cur.fetchall()


def get_latest_analyst_rating(entity_name: str) -> Optional[Dict[str, Any]]:
    """
    Fetch the most recent analyst rating for `entity_name`.

    Returns a dict with keys: {"as_of", "rating", "price_target"} or None if
    no rating exists.
    """
    with _ro_conn() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT as_of, rating, price_target
            FROM analyst_ratings r
            JOIN entities e ON e.id = r.entity_id
            WHERE lower(e.name)=lower(?)
            ORDER BY as_of DESC, r.id DESC
            LIMIT 1
            """,
            (entity_name,),
        )
        row = cur.fetchone()
        if row:
            return {"as_of": row[0], "rating": row[1], "price_target": row[2]}
        return None
