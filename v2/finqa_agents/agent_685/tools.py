import sqlite3
import os

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

def _fetch_amount(asset_class: str) -> float:
    """Internal helper to fetch the AUS net inflow amount (in billions) for a given asset class
    from the 2014 data stored in the SQLite database.
    """
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' was not found. Make sure synthetic_db_generator.py has been executed."
        )

    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_billion
            FROM aus_net_inflows_2014
            WHERE LOWER(asset_class) = LOWER(?)
            LIMIT 1;
            """,
            (asset_class,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Asset class '{asset_class}' not found in database.")
        return float(row[0])


def get_2014_fixed_income_inflows():
    """Return the 2014 AUS net inflows (in billions USD) for the fixed-income asset class that were linked
    to the acquisition of Deutsche Asset & Wealth Management’s stable value business."""
    return _fetch_amount("fixed income")


def get_2014_liquidity_products_inflows():
    """Return the 2014 AUS net inflows (in billions USD) for the liquidity-products asset class that were linked
    to the acquisition of RBS Asset Management’s money-market funds."""
    return _fetch_amount("liquidity products")


def compare_numbers(a: float, b: float, comparison: str = ">") -> bool:
    """Generic comparison tool.

    Args:
        a (float): First number.
        b (float): Second number.
        comparison (str): Comparison operator. Supported: ">", "<", ">=", "<=", "==", "!=".

    Returns:
        bool: Result of the comparison (a <op> b).
    """
    if comparison == ">":
        return a > b
    elif comparison == "<":
        return a < b
    elif comparison == ">=":
        return a >= b
    elif comparison == "<=":
        return a <= b
    elif comparison == "==":
        return a == b
    elif comparison == "!=":
        return a != b
    else:
        raise ValueError(f"Unsupported comparison operator: {comparison}")