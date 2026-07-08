import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper / internal function (NOT exposed as a tool) -------------------------
# ---------------------------------------------------------------------------

def _fetch_single_value(entity_column: str, date: str) -> float:
    """Internal helper to fetch a single cumulative value for an entity on the
    specified date. This function should not be used directly by an agent; it
    underlies the public tool abstractions below.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            f"SELECT {entity_column} FROM shareholder_returns WHERE LOWER(date)=LOWER(?)",
            (date,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No data found for date '{date}' in shareholder_returns table."
            )
        return float(row[0])
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Public tools available to the agent ---------------------------------------
# ---------------------------------------------------------------------------

def get_cumulative_value(entity: str, date: str) -> float:  # noqa: D401
    """Return the cumulative value (starting from an initial $100 investment)
    for a given *entity* on a particular *date*.

    Parameters
    ----------
    entity : str
        The entity for which to fetch the value. Accepted values (case
        insensitive):
        - "PMI"       : Philip Morris International common stock
        - "S&P 500"  : S&P 500 index
    date : str
        Date string as it appears in the dataset, e.g., "december 31 2015".

    Returns
    -------
    float
        The cumulative value in dollars.
    """
    entity_key = entity.strip().lower()
    if entity_key in {"pmi", "pm", "philipp morris", "philip morris international"}:
        column = "pmi_value"
    elif entity_key in {"s&p 500", "sp500", "s&p", "s and p 500"}:
        column = "sp500_value"
    else:
        raise ValueError(
            "Unsupported entity. Use 'PMI' for Philip Morris International or 'S&P 500'."
        )
    return _fetch_single_value(column, date)


def calculate_percentage_return(entity: str, start_date: str, end_date: str) -> float:  # noqa: D401
    """Calculate the cumulative percentage return for *entity* between two dates.

    This tool abstracts away all SQL operations. It first fetches the cumulative
    dollar values for *start_date* and *end_date* using `get_cumulative_value`
    and then computes the percentage return:  (final - initial) / initial * 100.

    The function rounds the result to two decimal places for consistency with
    financial reporting conventions.
    """
    initial_val = get_cumulative_value(entity, start_date)
    final_val = get_cumulative_value(entity, end_date)
    pct_return = (final_val - initial_val) / initial_val * 100.0
    # Round to two decimals to simplify downstream comparisons
    return round(pct_return, 2)


def list_supported_entities() -> List[str]:  # noqa: D401
    """List all entity identifiers that are valid inputs for the other tools.

    While not required to solve the main task, this tool helps an agent to
    discover which strings are acceptable when calling the primary tools.
    """
    return [
        "PMI",  # Philip Morris International
        "S&P 500",  # Standard & Poor's 500 Index
    ]
