import sqlite3
from pathlib import Path

# Default location for the SQLite database that the generator script creates
_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper (internal) function
# ---------------------------------------------------------------------------

def _open_conn(db_path: Path = _DB_PATH):
    """Open a read-only connection to the finance DB (utility)."""
    # Use URI mode so we can open the DB in read-only fashion. This avoids the
    # accidental creation of an empty DB in case the path is wrong.
    uri = f"file:{db_path.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)

# ---------------------------------------------------------------------------
# Public tool functions – These are the only things the agent will see.
# ---------------------------------------------------------------------------

def list_acquisition_targets():
    """
    Return a list with the names of all acquisition targets present in the
    financial database.
    Useful when the agent does not yet know the exact spelling of the target
    for which it needs information.
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT target FROM acquisitions ORDER BY target ASC;")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_total_purchase_price(target: str):
    """
    Given an acquisition target (e.g., "Sentinelle Medical"), return the total
    purchase price paid (in thousands of USD).
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT total_purchase_price
            FROM acquisitions
            WHERE target = ?;
            """,
            (target,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown acquisition target: {target}")
    return row[0]


def get_contingent_consideration_amount(target: str):
    """
    Given an acquisition target, return the portion of the purchase price that
    was structured as contingent consideration (in thousands of USD).
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT contingent_consideration
            FROM acquisitions
            WHERE target = ?;
            """,
            (target,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown acquisition target: {target}")
    return row[0]


# A potentially distracting but perfectly valid tool. It is *not* needed to
# compute the requested percentage, but the agent may choose to call it. This
# helps create a slightly more challenging environment by introducing an
# additional, non-essential branch in the decision tree.

def get_cash_payment_component(target: str):
    """
    Return the upfront cash portion (in thousands of USD) of the purchase price
    for the specified acquisition target.
    Although accurate, this information is *not* required for computing the
    ratio of contingent consideration to total purchase price.
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT cash_payment
            FROM acquisitions
            WHERE target = ?;
            """,
            (target,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown acquisition target: {target}")
    return row[0]
