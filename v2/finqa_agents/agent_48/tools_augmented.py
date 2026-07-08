import sqlite3
from pathlib import Path
from typing import List, Tuple

# Location of the **augmented** SQLite database that synthetic_db_generator_augmented.py
# produces.  The generator always writes to the same file name unless the caller
# overrides it.
DB_PATH = Path("synthetic_finance.db")

######################################################################
# Internal helper (NOT exposed as a tool)                            #
######################################################################


def _query_db(sql: str, params: Tuple = ()) -> List[Tuple]:
    """Execute a read-only SQL query against the augmented synthetic DB."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' was not found. Have you run synthetic_db_generator_augmented.py?"
        )
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

######################################################################
# PUBLIC TOOLS                                                      #
######################################################################


def list_available_categories() -> List[str]:
    """
    Return all obligation category names stored in the finance DB.
    Useful as a discovery helper when the agent is unsure about exact wording.
    """
    rows = _query_db("SELECT name FROM categories ORDER BY name;")
    return [r[0] for r in rows]


def list_subsidiaries_for_category(category_name: str) -> List[str]:
    """
    Given a *category_name*, return the subsidiaries that have at least one
    obligation booked under that category.  The list is sorted alphabetically.
    """
    rows = _query_db(
        """
        SELECT DISTINCT s.name
          FROM subsidiaries AS s
          JOIN subsidiary_obligations AS so ON so.subsidiary_id = s.id
          JOIN categories            AS c  ON c.id  = so.category_id
         WHERE c.name = ?
         ORDER BY s.name;
        """,
        (category_name,),
    )
    return [r[0] for r in rows]


def get_amounts_2013_2015(category_name: str, subsidiary_name: str) -> List[Tuple[int, float]]:
    """
    Retrieve obligation (year, amount) pairs for *category_name* restricted to
    *subsidiary_name* and to fiscal years 2013 – 2015 (inclusive).

    Splitting the date range across two separate tools forces the reasoning
    process to merge information from multiple sources.
    """
    rows = _query_db(
        """
        SELECT so.year, so.amount
          FROM subsidiary_obligations AS so
          JOIN categories    AS c  ON c.id  = so.category_id
          JOIN subsidiaries  AS s  ON s.id  = so.subsidiary_id
         WHERE c.name = ?
           AND s.name = ?
           AND so.year BETWEEN 2013 AND 2015
         ORDER BY so.year;
        """,
        (category_name, subsidiary_name),
    )
    return [(int(y), float(a)) for y, a in rows]


def get_amounts_2016_2017(category_name: str, subsidiary_name: str) -> List[Tuple[int, float]]:
    """
    Same as get_amounts_2013_2015 but for fiscal years 2016 – 2017.
    """
    rows = _query_db(
        """
        SELECT so.year, so.amount
          FROM subsidiary_obligations AS so
          JOIN categories    AS c  ON c.id  = so.category_id
          JOIN subsidiaries  AS s  ON s.id  = so.subsidiary_id
         WHERE c.name = ?
           AND s.name = ?
           AND so.year BETWEEN 2016 AND 2017
         ORDER BY so.year;
        """,
        (category_name, subsidiary_name),
    )
    return [(int(y), float(a)) for y, a in rows]
