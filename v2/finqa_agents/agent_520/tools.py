import argparse
import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper to fetch a single value from the database (internal use only)
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Execute the provided SQL query and return the first column of the first row (or None)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return row[0]

# ---------------------------------------------------------------------------
# Public tools – each function below represents an individual tool that an
# agent can call.  They encapsulate all DB access so that the agent never
# touches SQL directly.
# ---------------------------------------------------------------------------

def get_number_of_options_in_millions(category: str, report_date: str = "2015-12-26") -> float:
    """Return the number of stock-option awards (in millions) for the given category and report date.

    Parameters
    ----------
    category : str
        One of "vested", "expected_to_vest", or "total".
    report_date : str, optional
        Report date in ISO format YYYY-MM-DD.  Defaults to the 2015-12-26 snapshot used in the task.
    """
    value = _fetch_single_value(
        """
        SELECT num_options_millions
        FROM stock_option_awards
        WHERE category = ? AND report_date = ?
        """,
        (category, report_date),
    )
    if value is None:
        raise ValueError(f"No data found for category '{category}' on {report_date}.")
    return float(value)


def get_total_number_of_options_in_millions(report_date: str = "2015-12-26") -> float:
    """Convenience wrapper that returns the total number of stock-option awards (in millions) for a report date."""
    return get_number_of_options_in_millions("total", report_date)


def calculate_percentage(numerator: float, denominator: float, rounding: int = 0) -> str:
    """Calculate numerator/denominator as a percentage string.

    This tool exists so that an agent has to chain at least two tools
    (data-retrieval + calculation) to arrive at the answer.

    Parameters
    ----------
    numerator : float
        The part value.
    denominator : float
        The whole value that the percentage is relative to.
    rounding : int, optional
        Number of decimal places to round to (default 0 – nearest whole percent).
    """
    if denominator == 0:
        raise ValueError("Denominator cannot be zero when calculating a percentage.")
    percent_value = (numerator / denominator) * 100
    formatted = f"{round(percent_value, rounding):.{rounding}f}%" if rounding > 0 else f"{round(percent_value)}%"
    return formatted


# ---------------------------------------------------------------------------
# If run as a script, demonstrate basic usage (handy for local debugging)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="Print demo output and exit")
    args = parser.parse_args()

    if args.demo:
        vested = get_number_of_options_in_millions("vested")
        total = get_total_number_of_options_in_millions()
        print("Vested:", vested, "Total:", total)
        print("Percentage:", calculate_percentage(vested, total))