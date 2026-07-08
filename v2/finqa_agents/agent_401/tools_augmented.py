import sqlite3
from typing import List, Tuple, Dict, Any

DB_PATH = "synthetic_finance.db"  # Default path created by augmented DB generator

############################################################
# Internal helper – NOT exposed to the agent               #
############################################################

def _run_query(query: str, params: Tuple = ()) -> List[tuple]:
    """Execute a read-only query against the SQLite DB and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
        return rows
    finally:
        conn.close()

############################################################
# Exposed tools                                            #
############################################################

# ----------  DISCOVERY TOOLS  ----------

def list_business_units() -> List[str]:
    """
    Return all business-unit names that exist in the database (alphabetically).
    Useful when you are unsure of the exact spelling of a unit’s name.
    """
    rows = _run_query("SELECT name FROM business_units ORDER BY name;")
    return [r[0] for r in rows]

def get_business_unit_details(keyword: str) -> List[Tuple[int, str, str, str]]:
    """
    Return every business unit whose name includes the provided *keyword* (case-insensitive).
    Each element is a tuple: (id, name, region, segment).
    """
    pattern = f"%{keyword.lower()}%"
    rows = _run_query(
        """
        SELECT id, name, region, segment
        FROM business_units
        WHERE LOWER(name) LIKE ?
        ORDER BY name;
        """,
        (pattern,),
    )
    return rows

def list_metric_names() -> List[str]:
    """Return the canonical names of every metric in the database."""
    rows = _run_query("SELECT name FROM metrics ORDER BY name;")
    return [r[0] for r in rows]

def get_metric_info(keyword: str) -> List[Tuple[int, str, str]]:
    """
    Fuzzy-search metrics whose *name* contains the keyword (case-insensitive).
    Returns tuples of (id, name, category).
    """
    pattern = f"%{keyword.lower()}%"
    rows = _run_query(
        """
        SELECT id, name, category
        FROM metrics
        WHERE LOWER(name) LIKE ?
        ORDER BY name;
        """,
        (pattern,),
    )
    return rows

# ----------  DATA ACCESS TOOLS  ----------

def fetch_financial_fact(business_unit_id: int, metric_id: int, year: int) -> Dict[str, Any]:
    """
    Retrieve a single financial fact.

    Returns a dictionary with keys: id, value_million, currency.
    Raises ValueError if the fact is not found or is duplicated.
    """
    rows = _run_query(
        """
        SELECT id, value_million, currency
        FROM financial_facts
        WHERE business_unit_id = ? AND metric_id = ? AND year = ?;
        """,
        (business_unit_id, metric_id, year),
    )
    if not rows:
        raise ValueError("No financial fact found for the supplied identifiers.")
    if len(rows) > 1:
        raise ValueError("Data integrity error: multiple facts for the same BU/metric/year.")
    fid, val, ccy = rows[0]
    return {"id": fid, "value_million": float(val), "currency": ccy}

# ----------  FX CONVERSION  ----------

def convert_to_usd(value: float, currency: str, year: int) -> float:
    """
    Convert *value* expressed in *currency* to USD for a given *year* using the fx_rates table.
    If *currency* is already USD (case-insensitive) the original value is returned.
    """
    if currency.lower() == "usd":
        return value
    rows = _run_query(
        """
        SELECT usd_rate FROM fx_rates
        WHERE currency = ? AND year = ?;
        """,
        (currency.upper(), year),
    )
    if not rows:
        raise ValueError(f"FX rate not found for {currency} in {year}.")
    rate = rows[0][0]
    return value / rate

# ----------  CALCULATION  ----------

def compute_ratio(numerator: float, denominator: float, decimals: int = 2) -> float:
    """Return *numerator / denominator* rounded to *decimals* decimal places."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing a ratio.")
    return round(numerator / denominator, decimals)

# ----------  NOISE / DISTRACTION TOOLS  ----------

def get_random_comment_on_fact(fact_id: int) -> str:
    """
    Fetch a random comment (if any) attached to the given *fact_id*.
    Returns an empty string if no comment exists.  Purely informational.
    """
    rows = _run_query(
        """
        SELECT note FROM comments
        WHERE fact_id = ?
        ORDER BY RANDOM()
        LIMIT 1;
        """,
        (fact_id,),
    )
    return rows[0][0] if rows else ""