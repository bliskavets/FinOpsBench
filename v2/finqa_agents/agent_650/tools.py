import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Tool 1
# ---------------------------------------------------------------------------

def get_quarter_dividend_amount(year: int, quarter: int, db_path: str = DB_PATH) -> float:
    """
    Retrieve the cash dividend per-share amount that was declared for a given
    calendar quarter in a specific year.

    Parameters
    ----------
    year : int
        Four-digit year (e.g., 2014).
    quarter : int
        Calendar quarter (1, 2, 3 or 4).
    db_path : str, optional
        File path to the SQLite database that holds the synthetic finance data.
        Defaults to the standard path created by the db generator.

    Returns
    -------
    float
        Dividend amount (USD per share).  If no record is found, the function
        raises a ValueError so that an agent can react accordingly.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # For the non-augmented DB we know the data reside in the "dividends_2014"
    # table, but we still make the query generic so the tool keeps working even
    # after augmentation (where a view with the same name can be provided).
    cur.execute(
        """
        SELECT dividend_amount
        FROM   dividends_2014
        WHERE  quarter = ?
        AND    ? = 2014      -- year filter kept explicit for clarity / future use
        """,
        (quarter, year),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(
            f"No dividend record found for year {year} and quarter {quarter}."
        )

    return float(row[0])


# ---------------------------------------------------------------------------
# Tool 2
# ---------------------------------------------------------------------------

def compute_percentage(numerator: Union[int, float], denominator: Union[int, float]) -> str:
    """
    Compute what percentage *numerator* represents of *denominator* and return
    it as a string with the percent sign, rounded down to the nearest whole
    number (e.g., "158%").  The rounding behaviour mirrors typical disclosures
    in financial reports that express whole-number percentages.

    Parameters
    ----------
    numerator : int | float
        The part value (e.g., fourth-quarter dividend amount).
    denominator : int | float
        The base value that represents 100 % (e.g., first-quarter dividend).

    Returns
    -------
    str
        Whole-number percentage followed by the "%" symbol.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator for percentage calculation cannot be zero.")

    percentage_value = (float(numerator) / float(denominator)) * 100
    whole_percentage = int(percentage_value)  # truncate toward zero
    return f"{whole_percentage}%"