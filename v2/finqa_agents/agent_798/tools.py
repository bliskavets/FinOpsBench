import sqlite3
from typing import Dict, Optional

DB_PATH = "synthetic_finance.db"  # All tools assume the DB was created here by the generator

# -----------------------------------------------------------------------------
# Helper – internal; not exposed as a tool for the agent.
# -----------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple) -> Optional[int]:
    """Executes a SELECT that is expected to return a single integer cell."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            return None
        return row[0]
    finally:
        conn.close()

# -----------------------------------------------------------------------------
# Tool 1 – obtain the TOTAL contractual amount for a given obligation category
# -----------------------------------------------------------------------------

def get_total_obligation(category: str) -> int:
    """
    Return the total contractual amount (in thousands of USD) that is outstanding
    for the provided obligation category.

    Example usage:
        >>> get_total_obligation("long-term debt")
        6424582
    """
    result = _fetch_single_value(
        """
        SELECT total FROM contractual_obligations WHERE lower(category)=lower(?)
        """,
        (category,),
    )
    if result is None:
        raise ValueError(f"Category '{category}' not found in database")
    return result

# -----------------------------------------------------------------------------
# Tool 2 – obtain the amount scheduled to be paid within a specific time bucket
# -----------------------------------------------------------------------------

def get_obligation_amount_by_bucket(category: str, bucket: str) -> int:
    """
    Retrieve the amount (in thousands of USD) scheduled to be paid for a given
    obligation category in the selected time bucket.

    Valid buckets (case-insensitive):
        - less_than_1_year
        - years_1_3
        - years_3_5
        - more_than_5_years

    Example usage:
        >>> get_obligation_amount_by_bucket("long-term debt", "less_than_1_year")
        619373
    """
    bucket_map: Dict[str, str] = {
        "less_than_1_year": "less_than_1_year",
        "years_1_3": "years_1_3",
        "years_3_5": "years_3_5",
        "more_than_5_years": "more_than_5_years",
    }
    bucket_column = bucket_map.get(bucket.lower())
    if bucket_column is None:
        raise ValueError(
            "Invalid bucket. Must be one of: " + ", ".join(bucket_map.keys())
        )

    query = f"SELECT {bucket_column} FROM contractual_obligations WHERE lower(category)=lower(?)"
    result = _fetch_single_value(query, (category,))
    if result is None:
        raise ValueError(f"Category '{category}' not found in database")
    return result
