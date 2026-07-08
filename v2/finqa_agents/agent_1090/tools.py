import sqlite3
from pathlib import Path
from typing import Union

# ---------------------------------------------------------------------------
# Helper – internal: open the local synthetic DB (read-only).
# ---------------------------------------------------------------------------
_DB_PATH = Path(__file__).with_name("synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return a *read-only* connection to the synthetic finance DB.

    The DB file is expected to live in the same directory as this module. Each
    call opens a new connection to keep the implementation simple and fully
    stateless from the agent’s perspective. Connections are opened in URI
    read-only mode so that an agent cannot tamper with the data.
    """
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True, check_same_thread=False)

# ---------------------------------------------------------------------------
# Public tools exposed to the agent.
# ---------------------------------------------------------------------------


def get_total_printing_papers_sales_millions(year: int) -> float:
    """Return *global* Printing Papers sales for the given year, in millions USD.

    Example:
        >>> get_total_printing_papers_sales_millions(2014)
        5720.0
    """
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT sales_millions FROM total_printing_papers_sales WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No total printing-papers sales found for year {year}.")
        return float(row[0])


def get_region_printing_papers_sales_billion(region: str, year: int) -> float:
    """Return regional net sales for Printing Papers (in *billions* USD).

    The region string is case-insensitive; e.g. "north america" or
    "North America" both work.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT sales_billion
              FROM region_printing_papers_net_sales
             WHERE lower(region) = lower(?)
               AND year = ?;
            """,
            (region, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No regional printing-papers sales for region '{region}' and year {year}."
            )
        return float(row[0])


def convert_billions_to_millions(amount_billion: Union[int, float]) -> float:
    """Utility to convert an amount expressed in **billions** USD into **millions**.

    Example:
        >>> convert_billions_to_millions(2.1)
        2100.0
    """
    return float(amount_billion) * 1000.0


def calculate_percentage(part: Union[int, float], whole: Union[int, float]) -> int:
    """Return the rounded percentage (int) that *part* represents of *whole*.

    Example:
        >>> calculate_percentage(2100, 5720)
        37
    """
    if whole == 0:
        raise ZeroDivisionError("'whole' cannot be zero when calculating percentage.")
    return round(100 * float(part) / float(whole))