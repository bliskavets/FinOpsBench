import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # Default location created by synthetic_db_generator.py

#####################################################################
# Tool 1: fetch a list of all contractual-obligation categories.    #
#####################################################################

def list_all_obligation_categories() -> List[str]:
    """Return a list with the names of every obligation category present
    in the contractual_obligations table.

    This tool is mostly informational – it may help an agent discover
    which categories exist before drilling down into any one of them.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("SELECT category FROM contractual_obligations;")
    rows = cur.fetchall()

    conn.close()
    return [r[0] for r in rows]

#####################################################################
# Tool 2: obtain the total contractual obligations for a category.  #
#####################################################################

def get_total_obligations(category: str) -> float:
    """Given a category name (e.g. "Property & Casualty"), return the
    total amount of contractual obligations recorded for that category.
    The figure is returned as a raw number (same units as stored).
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute(
        """
        SELECT total
        FROM contractual_obligations
        WHERE category = ?;
        """,
        (category,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Category '{category}' not found in database")
    return float(row[0])

#########################################################################
# Tool 3: obtain the <1-year due amount for a specific obligation type. #
#########################################################################

def get_less_than_one_year_due(category: str) -> float:
    """Return the amount of contractual obligations due in less than
    one year for the provided category.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute(
        """
        SELECT less_than_1_year
        FROM contractual_obligations
        WHERE category = ?;
        """,
        (category,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Category '{category}' not found in database")
    return float(row[0])

###############################################################
# Tool 4: compute a percentage with standard financial format #
###############################################################

def calculate_percentage(part: float, whole: float, decimals: int = 1) -> str:
    """Utility tool that returns the formatted percentage of `part` over
    `whole`.  By default it rounds to one decimal place and appends the
    percent sign – e.g. 26.4%.
    """
    if whole == 0:
        raise ZeroDivisionError("Cannot divide by zero when computing percentage")
    pct = (part / whole) * 100
    return f"{pct:.{decimals}f}%"