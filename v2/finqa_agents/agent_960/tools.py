import os
import sqlite3
from typing import Optional

"""
tools.py

A small collection of helper tools an agent can invoke in order to
reason about the company’s scheduled debt maturities.  These helpers
wrap the underlying SQLite database created by `synthetic_db_generator.py`.
The agent is NOT given direct SQL access – it must rely on these abstractions.

Available tools
---------------
1. get_amount_for_year(label)
   Return the amount (in millions) for a single year label
   (e.g., "2018", "thereafter", "total").

2. get_total_debt_maturities()
   Convenience wrapper that returns the grand-total row found in the
   source table.

3. get_sum_after_year(year)
   Aggregate helper that adds up all maturity amounts whose label is a
   numeric year strictly greater than the supplied argument plus the
   special "thereafter" bucket.

4. calculate_percentage(part, whole)
   Pure utility that converts a numerator/denominator pair into a
   percentage string rounded to the nearest whole number (e.g., "69%").

The combination of these tools is sufficient – but requires multiple
steps – to answer the question: "what percentage of total maturities of
debt come due after 2019?"
"""

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

_DB_ENV_VAR = "SYNTHETIC_DB_PATH"
_DEFAULT_DB_PATH = "synthetic_finance.db"


def _get_db_connection():
    """Open a read-only connection to the synthetic database."""
    db_path = os.getenv(_DB_ENV_VAR, _DEFAULT_DB_PATH)
    # `uri=True` with `mode=ro` ensures the file must already exist and is read-only
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Public agent-facing tools
# ---------------------------------------------------------------------------

def get_amount_for_year(label: str) -> Optional[int]:
    """Return the maturity amount (in millions) for a given label.

    Parameters
    ----------
    label : str
        Either a 4-digit year such as "2017" or a special bucket label
        like "thereafter" or "total" (case-insensitive).

    Returns
    -------
    int | None
        The corresponding amount or None if the label is not present.
    """
    label_norm = label.strip().lower()
    with _get_db_connection() as conn:
        cur = conn.execute(
            "SELECT amount FROM debt_maturities WHERE LOWER(year)=?", (label_norm,)
        )
        row = cur.fetchone()
    return row[0] if row else None


def get_total_debt_maturities() -> Optional[int]:
    """Convenience wrapper that retrieves the grand-total line."""
    return get_amount_for_year("total")


def get_sum_after_year(year: int) -> int:
    """Return the sum of maturities coming due strictly after *year*.

    This includes both numeric labels greater than *year* and the special
    "thereafter" bucket.
    """
    total = 0
    with _get_db_connection() as conn:
        for lbl, amt in conn.execute("SELECT year, amount FROM debt_maturities"):
            lbl_low = lbl.lower()
            if lbl_low == "thereafter":
                total += amt
            else:
                try:
                    y_int = int(lbl_low)
                    if y_int > year:
                        total += amt
                except ValueError:
                    # Non-numeric label that is not "thereafter" – ignore.
                    pass
    return total


def calculate_percentage(part: int, whole: int) -> str:
    """Convert a fraction to a percentage string rounded to the nearest integer."""
    if whole == 0:
        raise ZeroDivisionError("Denominator cannot be zero.")
    percent = round(part / whole * 100)
    return f"{percent}%"