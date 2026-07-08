import sqlite3
from typing import List, Union

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def get_periods_with_vested_awards(db_path: str = DB_PATH) -> List[str]:
    """Return a list of period labels (e.g. "2017", "2016_transition") for which we
    have stored total fair value of restricted stock & performance awards vested.
    The function hides the underlying SQL and only exposes the information that an
    agent needs to decide which individual periods to inspect with another tool.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT year_label FROM vested_awards ORDER BY period_end;")
    labels = [row[0] for row in cur.fetchall()]
    conn.close()
    return labels


def get_total_fair_value(period_label: str, db_path: str = DB_PATH) -> float:
    """Return the total fair value (in millions of USD) of restricted stock &
    performance awards vested for the specified fiscal period label. If the label
    is unknown this raises a ValueError so that an agent can react accordingly.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        "SELECT fair_value FROM vested_awards WHERE year_label = ? LIMIT 1;",
        (period_label,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Unknown period label: {period_label}")
    return float(row[0])


def calculate_percentage_change(new_value: Union[int, float], old_value: Union[int, float]) -> str:
    """Given two numeric values, compute the percentage change from *old_value* to
    *new_value* and return it as a percentage string rounded to the nearest whole
    percent, e.g. "69%".  A positive change produces a positive percentage and a
    negative change produces a negative percentage (with a minus sign).
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when calculating percentage change")
    change = (float(new_value) - float(old_value)) / float(old_value) * 100.0
    rounded = int(round(change))
    return f"{rounded}%"