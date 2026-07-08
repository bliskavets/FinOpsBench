import sqlite3

########################################
# tools.py                             #
#                                      #
# A collection of helper functions     #
# ("tools") that an agent can use to   #
# reason over the synthetic finance    #
# database.                            #
########################################

DATABASE_PATH = "synthetic_finance.db"


def get_general_admin_expense(year: int, db_path: str = DATABASE_PATH) -> float:
    """
    Retrieve the General & Administrative (G&A) expense for a specific fiscal
    year.

    Parameters
    ----------
    year : int
        The fiscal year for which the expense is requested (e.g., 2011, 2012).
    db_path : str, optional
        Path to the SQLite database. Defaults to the standard generated file
        "synthetic_finance.db".

    Returns
    -------
    float
        The G&A expense expressed in millions of USD for the requested year.

    Raises
    ------
    ValueError
        If the requested year is not found in the database.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute(
        """
        SELECT expense_million
          FROM general_admin_expenses
         WHERE year = ?
        """,
        (year,),
    )

    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"No G&A expense data available for year {year}.")

    return float(row[0])


def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """
    Compute the percentage change between two numeric values.

    Parameters
    ----------
    old_value : float
        The baseline value (denominator).
    new_value : float
        The new value (numerator).

    Returns
    -------
    float
        Percentage change from old_value to new_value, rounded to one decimal
        place. Positive numbers indicate an increase; negative numbers indicate
        a decrease.

    Example
    -------
    >>> calculate_percentage_change(100, 110)
    10.0
    """
    if old_value == 0:
        raise ValueError("old_value cannot be zero when calculating percentage change.")

    return round((new_value - old_value) / old_value * 100, 1)