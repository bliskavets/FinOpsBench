"""tools_augmented.py

An expanded set of tool abstractions that operate on the augmented synthetic
SQLite database produced by *synthetic_db_generator_augmented.py*.
The correct answer to the benchmark question (the percentage increase in Aon's
consolidated revenue from 2010 → 2011) can still be obtained—but now via
a multi-hop chain:

1. list_company_segments() – discover the three Aon segments.
2. get_segment_revenue()    – pull revenue for each segment & year.
3. sum_company_revenue()    – optional helper to aggregate segments.
4. calculate_percentage_change() and format_percent_round() – compute & format
   the final answer.

In addition to the essential tools, several realistic but irrelevant utilities
are exposed to act as potential distractions for an LLM agent.
"""
from __future__ import annotations

import math
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple, Union

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent directly)
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance.db")  # expected default location


def _ensure_db():
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{_DB_PATH}' not found. Run the synthetic_db_generator_augmented.py script first."
        )


def _query(sql: str, params: Tuple = ()) -> List[Tuple]:
    _ensure_db()
    with sqlite3.connect(str(_DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(sql, params)
        return cur.fetchall()


# ---------------------------------------------------------------------------
# Public tool functions (visible to the agent)
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return a list of all company names available in the database."""
    rows = _query("SELECT name FROM companies ORDER BY name;")
    return [row[0] for row in rows]


def list_company_segments(company_name: str) -> List[str]:
    """List the business segments that belong to *company_name*.

    Example
    -------
    >>> list_company_segments("Aon")
    ["HR Solutions", "Risk Solutions", "Corporate / Other"]
    """
    rows = _query(
        """
        SELECT bs.segment_name
        FROM business_segments AS bs
        JOIN companies AS c ON c.company_id = bs.company_id
        WHERE c.name = ?
        ORDER BY bs.segment_id;
        """,
        (company_name,),
    )
    return [row[0] for row in rows]


def get_segment_revenue(company_name: str, segment_name: str, year: int) -> float:
    """Return revenue (in millions USD) for a specific company segment in a given year."""
    rows = _query(
        """
        SELECT sf.revenue
        FROM segment_financials AS sf
        JOIN business_segments AS bs ON bs.segment_id = sf.segment_id
        JOIN companies AS c ON c.company_id = bs.company_id
        WHERE c.name = ? AND bs.segment_name = ? AND sf.year = ?;
        """,
        (company_name, segment_name, year),
    )
    if not rows:
        raise ValueError(
            f"No revenue data found for company='{company_name}', segment='{segment_name}', year={year}."
        )
    return float(rows[0][0])


def sum_company_revenue(company_name: str, year: int) -> float:
    """Aggregate revenue across all segments for *company_name* in *year*."""
    rows = _query(
        """
        SELECT SUM(sf.revenue) AS total_rev
        FROM segment_financials AS sf
        JOIN business_segments AS bs ON bs.segment_id = sf.segment_id
        JOIN companies AS c ON c.company_id = bs.company_id
        WHERE c.name = ? AND sf.year = ?;
        """,
        (company_name, year),
    )
    if rows[0][0] is None:
        raise ValueError(f"No aggregate revenue found for company='{company_name}' year={year}.")
    return float(rows[0][0])


def calculate_percentage_change(new_value: float, old_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*."""
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when calculating percentage change.")
    return (new_value - old_value) / old_value * 100.0


def format_percent_round(value: float) -> str:
    """Round *value* to nearest whole number and append a percent sign."""
    return f"{int(round(value))}%"

# ---------------------------------------------------------------------------
# Distracting / non-essential utilities
# ---------------------------------------------------------------------------

def get_company_acquisition_history(company_name: str) -> List[Dict]:
    """Return a list of acquisition events for *company_name* (purely distractive)."""
    rows = _query(
        """
        SELECT acquiree, acq_date, price_musd
        FROM acquisitions AS a
        JOIN companies AS c ON c.company_id = a.company_id
        WHERE c.name = ?
        ORDER BY acq_date;
        """,
        (company_name,),
    )
    return [dict(acquiree=r[0], acq_date=r[1], price_musd=r[2]) for r in rows]


def get_average_fx_rate(currency_code: str, start_date: str, end_date: str) -> float:
    """Return average USD exchange rate for *currency_code* between two ISO dates (distractor)."""
    # Validate dates
    try:
        start = datetime.fromisoformat(start_date)
        end = datetime.fromisoformat(end_date)
    except ValueError as e:
        raise ValueError("Dates must be in ISO format YYYY-MM-DD") from e

    if end < start:
        raise ValueError("end_date must not be earlier than start_date.")

    rows = _query(
        """
        SELECT AVG(usd_rate) AS avg_rate
        FROM fx_rates
        WHERE currency_code = ? AND date BETWEEN ? AND ?;
        """,
        (currency_code, start_date, end_date),
    )
    if rows[0][0] is None:
        raise ValueError("No FX data in requested interval.")
    return float(rows[0][0])

# Aliases to maintain naming parity with the non-augmented environment
round_to_whole_percent = format_percent_round
