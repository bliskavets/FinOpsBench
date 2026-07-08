import sqlite3
from functools import lru_cache
from typing import List, Dict, Tuple

_DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

#######################################################################
# Low-level internal helpers (NOT exposed to the agent)               #
#######################################################################

def _fetch_one(query: str, params: Tuple = ()):
    """Internal helper that executes a SQL query expected to return a single row."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Query returned no results")
    return row

#######################################################################
# Public tools available to the agent                                 #
#######################################################################

def list_espp_years() -> List[int]:
    """Return a list of every fiscal year for which ESPP issuance data is available."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT year FROM espp_issuances ORDER BY year ASC;")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_espp_issuance_data(year: int) -> Dict[str, float]:
    """Return the shares issued and weighted-average price for a given year.

    Output dictionary keys:
        - shares: int – number of shares issued under the ESPP in *year*
        - price:  float – weighted-average issuance price in *year*
    """
    shares, price = _fetch_one(
        "SELECT shares_issued, weighted_avg_price FROM espp_issuances WHERE year = ?;",
        (year,),
    )
    return {"shares": shares, "price": price}


def calculate_yearly_espp_value(shares: int, price: float) -> float:
    """Calculate the dollar value of an ESPP issuance for a single year."""
    return round(shares * price, 2)
