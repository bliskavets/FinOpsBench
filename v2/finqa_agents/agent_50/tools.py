import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default location created by `synthetic_db_generator.py`


def _get_db_connection(db_path: Optional[str] = None):
    """Internal helper to obtain a read-only SQLite connection to the synthetic finance DB."""
    path = db_path or DB_PATH
    return sqlite3.connect(path)


def get_pre_true_up_shares(class_name: str, db_path: Optional[str] = None) -> int:
    """
    Return the number of shares of the specified stock class outstanding *before* the true-up.

    Parameters
    ----------
    class_name : str
        The textual name of the stock class (e.g., "class usa").  Case-insensitive match is used.
    db_path : str, optional
        Custom path to the SQLite database (defaults to synthetic_finance.db).
    """
    conn = _get_db_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT pre_true_up FROM stock_true_up
         WHERE LOWER(class_name) = LOWER(?)
        """,
        (class_name,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Class '{class_name}' not found in database")
    return row[0]


def get_post_true_up_shares(class_name: str, db_path: Optional[str] = None) -> int:
    """
    Return the number of shares of the specified stock class outstanding *after* the true-up.

    Parameters
    ----------
    class_name : str
        The textual name of the stock class (e.g., "class usa").  Case-insensitive match is used.
    db_path : str, optional
        Custom path to the SQLite database (defaults to synthetic_finance.db).
    """
    conn = _get_db_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT post_true_up FROM stock_true_up
         WHERE LOWER(class_name) = LOWER(?)
        """,
        (class_name,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Class '{class_name}' not found in database")
    return row[0]


def calculate_difference(pre_shares: int, post_shares: int) -> int:
    """
    Calculate the numerical difference between the number of shares prior to the true-up and
    the number of shares after the true-up.

    This helper exists as a separate tool to encourage a multi-hop reasoning path.  It simply returns
    `pre_shares - post_shares`.
    """
    return pre_shares - post_shares
