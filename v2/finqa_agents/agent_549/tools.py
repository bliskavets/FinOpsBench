import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

#######################################################################
# Tools – thin wrappers around the database.
# These are the **only** interfaces that an agent can invoke to retrieve
# information.  Direct SQL access is *not* exposed.
#######################################################################

def _get_connection() -> sqlite3.Connection:
    """Return a read-only connection to the local SQLite DB."""
    # SQLite URI opening in read-only mode makes sure the DB is never mutated
    uri = f"file:{DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# --------------------------------------------------------------------
# Level-1 tool: retrieve ids of option contracts for a given year.
# --------------------------------------------------------------------

def fetch_option_ids_by_year(expiration_year: int) -> List[int]:
    """
    Return a list with the *internal identifiers* of all option contracts that
    expire in the specified year.  No other information is provided at this
    stage.  The id(s) can be used with other tools to drill down into the
    details of each contract.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT id
            FROM option_contracts
            WHERE expiration_year = ?
            """,
            (expiration_year,),
        )
        results = [row[0] for row in cur.fetchall()]
    return results


# --------------------------------------------------------------------
# Level-2 tool: obtain the key attributes of a single option by id.
# --------------------------------------------------------------------

def get_option_attributes(option_id: int) -> Dict[str, str]:
    """
    Given an *option_id* (obtained using fetch_option_ids_by_year), return a
    dictionary with the following keys:
        - option_type      ("put" or "call")
        - expiration_year
        - average_price    (float)
        - volume_per_day   (int)
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT option_type, expiration_year, average_price, volume_per_day
            FROM option_contracts
            WHERE id = ?
            """,
            (option_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No option contract found with id={option_id}.")

    option_type, year, price, volume = row
    return {
        "option_type": option_type,
        "expiration_year": year,
        "average_price": float(price),
        "volume_per_day": int(volume),
    }


# --------------------------------------------------------------------
# Convenience tool: aggregate summary for a given type & year.
# --------------------------------------------------------------------

def summarize_average_price(expiration_year: int, option_type: str) -> float:
    """
    Return *only* the average exercise price for contracts that match the given
    `option_type` and `expiration_year`.  If multiple contracts exist, their
    (volume-weighted) average is **not** calculated – instead, the simple
    arithmetic mean of the individual average prices is returned so that the
    calling agent may decide what to do with it.
    """
    option_type = option_type.lower().strip()
    assert option_type in {"put", "call"}, "option_type must be either 'put' or 'call'."

    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT average_price
            FROM option_contracts
            WHERE expiration_year = ? AND option_type = ?
            """,
            (expiration_year, option_type),
        )
        prices = [row[0] for row in cur.fetchall()]

    if not prices:
        raise ValueError(
            f"No {option_type} option contracts found for expiration_year {expiration_year}."
        )

    # Return the arithmetic mean so that the caller can still do further maths
    return float(sum(prices) / len(prices))
