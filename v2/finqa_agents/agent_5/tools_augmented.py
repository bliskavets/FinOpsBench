import sqlite3
from typing import List, Optional
import os

# ---------------------------------------------------------------------------
# Path to the *augmented* SQLite database created by
# synthetic_db_generator_augmented.py.  The correct plan (and any agent)
# must make sure this file exists **before** importing and using the tools.
# ---------------------------------------------------------------------------
DB_PATH = "./synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helper
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Execute a SELECT expected to return a single row with a single
    numeric column.  Returns ``None`` if no row is found."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


def _fetch_single_int(query: str, params: tuple) -> Optional[int]:
    """Same as :pyfunc:`_fetch_single_value` but for integers."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else int(row[0])


# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------


def list_all_products() -> List[str]:
    """
    Return the *names* of every product contained in the database.  Can be
    useful for exploration or to spot similarly named (but irrelevant)
    products.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT name FROM product_dimension ORDER BY name;")
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def list_all_measures() -> List[str]:
    """Return the names of every financial measure available."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT name FROM measure_dimension ORDER BY name;")
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def get_product_id_by_exact_name(product_name: str) -> int:
    """
    Translate a *product name* to its internal ID.
    Raises ``ValueError`` if the name is unknown.
    """
    product_id = _fetch_single_int(
        "SELECT id FROM product_dimension WHERE name = ?;", (product_name,)
    )
    if product_id is None:
        raise ValueError(f"Unknown product name: {product_name}")
    return product_id


def find_products_by_keyword(keyword: str) -> List[str]:
    """
    Fuzzy-search utility: return product names that *contain* the supplied
    keyword (case-insensitive).  Mainly provided as a distractor – there
    are many products that match common keywords like "loan".
    """
    keyword_like = f"%{keyword.lower()}%"
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT name FROM product_dimension WHERE lower(name) LIKE ? ORDER BY name;",
        (keyword_like,),
    )
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def get_measure_id_by_exact_name(measure_name: str) -> int:
    """
    Translate a *measure name* (e.g., ``"fair_value"``) to its ID.  Raises
    ``ValueError`` if the name is not found.
    """
    meas_id = _fetch_single_int(
        "SELECT id FROM measure_dimension WHERE name = ?;", (measure_name,)
    )
    if meas_id is None:
        raise ValueError(f"Unknown measure name: {measure_name}")
    return meas_id


def get_measure_value(product_id: int, year: str, measure_id: int) -> float:
    """
    Fetch the numeric *value* for a given (product, year, measure)
    combination.  Returns the value *in billions of dollars* exactly as
    stored in the DB.  Raises ``ValueError`` if no such combination is
    present.
    """
    value = _fetch_single_value(
        """
        SELECT value
          FROM product_measure_fact
         WHERE product_id = ? AND year = ? AND measure_id = ?;
        """,
        (product_id, year, measure_id),
    )
    if value is None:
        raise ValueError(
            f"No data for product_id={product_id}, year={year}, measure_id={measure_id}"
        )
    return value


def compute_percentage_growth(old_value: float, new_value: float) -> float:
    """Compute the percentage growth from *old_value* to *new_value*."""
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute growth – denominator is zero.")
    return (new_value - old_value) / old_value * 100.0


# ---------------------------------------------------------------------------
# Convenience wrappers (multi-hop friendly but *not* strictly required)
# ---------------------------------------------------------------------------


def get_measure_value_by_names(product_name: str, year: str, measure_name: str) -> float:
    """
    One-shot helper that internally resolves the product & measure IDs.  It
    simply chains :pyfunc:`get_product_id_by_exact_name`,
    :pyfunc:`get_measure_id_by_exact_name` and
    :pyfunc:`get_measure_value`.  An agent could use either this direct
    function or the individual lower-level functions.
    """
    pid = get_product_id_by_exact_name(product_name)
    mid = get_measure_id_by_exact_name(measure_name)
    return get_measure_value(pid, year, mid)
