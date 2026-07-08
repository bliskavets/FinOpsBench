import sqlite3
from pathlib import Path
from typing import List, Union

# ---------------------------------------------------------------------------
# Path to the *augmented* SQLite database created by
# `synthetic_db_generator_augmented.py`.
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance.db")


# =============================== INTERNAL HELPERS ==========================

def _query_financial_metric(
    *, year: int, instrument: str, value_type: str
) -> float:
    """Return **amount_billion** for the given key triple.

    Parameters
    ----------
    year        : Calendar year (e.g., ``2014``)
    instrument  : Name of the financial instrument (e.g., ``"CDS"``)
    value_type  : Granularity / subtype of the metric (e.g.,
                  ``"average_excluded"``, ``"period_end_excluded"``)
    """

    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_billion
              FROM financial_metrics
             WHERE year = ?
               AND instrument = ?
               AND value_type = ?
            """,
            (year, instrument, value_type),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No entry found for (year={year}, instrument={instrument}, value_type={value_type})."
            )
        return float(row[0])


def _distinct(column: str, *, where_clause: str = "", params: tuple = ()) -> List[str]:
    """Utility to pull *distinct* values from *column* in *financial_metrics*."""
    query = f"SELECT DISTINCT {column} FROM financial_metrics " + where_clause
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return sorted(record[0] for record in cur.fetchall())


# =============================== PUBLIC TOOLS ==============================
# (Visible to the agent)
# ---------------------------------------------------------------------------


def list_all_instruments() -> List[str]:
    """Return a list of *all* instrument names present in the database.

    Example
    -------
    >>> list_all_instruments()
    ['CDS', 'CommercialPaper', 'Repos']
    """

    return _distinct("instrument")


def list_value_types(instrument: Union[str, None] = None) -> List[str]:
    """Return distinct *value_type* strings.

    If *instrument* is provided, only value-types applicable to that instrument
    are returned.  Otherwise, the union across every instrument is produced.
    """

    if instrument is None:
        return _distinct("value_type")
    return _distinct("value_type", where_clause="WHERE instrument = ?", params=(instrument,))


def get_financial_metric(year: int, instrument: str, value_type: str) -> float:
    """Fetch the metric (in **billions USD**) for the specified triple.

    This is the *generic* retrieval function covering any instrument / metric
    combination.
    """

    return _query_financial_metric(year=year, instrument=instrument, value_type=value_type)


def get_cds_metric(year: int, value_type: str = "average_excluded") -> float:
    """Specialised helper for *Certificates of Deposit* (CDS).

    Internally calls :func:`get_financial_metric` with ``instrument='CDS'``.
    """

    return get_financial_metric(year, instrument="CDS", value_type=value_type)


def get_commercial_paper_metric(year: int, value_type: str = "average_excluded") -> float:
    """Retrieve a Commercial-Paper metric.  (Often irrelevant but useful as a
    distractor.)"""

    return get_financial_metric(year, instrument="CommercialPaper", value_type=value_type)


# ---------------------------------------------------------------------------
# Numeric utilities (unchanged from minimal toolkit)
# ---------------------------------------------------------------------------

def compute_percent_change(new_value: float, old_value: float) -> float:
    """Compute percentage change from *old_value* → *new_value*."""
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing percent change.")
    return (new_value - old_value) / old_value * 100.0


def round_and_format_percent(value: float) -> str:
    """Round to nearest whole percent and append the percent sign.

    Example: ``174.8`` → ``"175%"``
    """
    return f"{round(value)}%"