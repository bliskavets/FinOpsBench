import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

############################
# Tool 1
############################

def fetch_segment_sales(year: int, segment_name: str) -> Union[int, float]:
    """Return the net sales amount (in millions) for a given segment and year.
    Segment names are stored in snake_case inside the database, e.g.
    "services_and_software" or "products_and_systems_integration".
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_millions
        FROM net_sales
        WHERE segment = ? AND year = ?
        """,
        (segment_name, year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No data for segment '{segment_name}' in year {year}.")
    return row[0]

############################
# Tool 2
############################

def fetch_total_sales(year: int) -> Union[int, float]:
    """Return the consolidated net sales amount (in millions) for the specified year."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_millions
        FROM net_sales
        WHERE segment = 'total_net_sales' AND year = ?
        """,
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Total net sales for year {year} not found.")
    return row[0]

############################
# Tool 3
############################

def compute_percentage(numerator: Union[int, float], denominator: Union[int, float], decimals: int = 1) -> str:
    """Compute numerator / denominator * 100 and return it as a string with a '%' sign.
    The result is rounded to the specified number of decimal places.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing percentage.")
    percentage_value = round((numerator / denominator) * 100, decimals)
    return f"{percentage_value}%"