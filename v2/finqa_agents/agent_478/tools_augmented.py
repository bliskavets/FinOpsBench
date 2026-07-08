"""
tools_augmented.py
------------------
A richer toolbox that works with the *augmented* synthetic_finance.db.  The
schema is documented inside `synthetic_db_generator_augmented.py`.

The design goal is to expose the underlying information in several granular
steps so that a language-model agent has to chain multiple tool calls to reach
an answer.  Some functions return *partial* information that becomes useful
only when combined with other tools.  A handful of distractor utilities are
included to increase the branching factor of the decision space.
"""

from __future__ import annotations

import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

_DB_PATH = Path("synthetic_finance.db")


def _ro_conn() -> sqlite3.Connection:
    """Return a read-only SQLite connection to the synthetic DB."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected SQLite file at '{_DB_PATH.resolve()}', but it does not exist."
        )
    return sqlite3.connect(f"file:{_DB_PATH.as_posix()}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Dimension discovery tools – help an agent *explore* the DB content.
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return all company names available in the database (alphabetical order)."""
    with _ro_conn() as conn:
        cur = conn.execute("SELECT name FROM companies ORDER BY name;")
        return [row[0] for row in cur.fetchall()]


def list_report_dates(company_name: str) -> List[str]:
    """Return all report dates for the given company (ascending chronological order)."""
    with _ro_conn() as conn:
        cur = conn.execute(
            """
            SELECT r.report_date
            FROM   reports r
            JOIN   companies c ON r.company_id = c.company_id
            WHERE  c.name = ?
            ORDER BY r.report_date;
            """,
            (company_name,),
        )
        return [row[0] for row in cur.fetchall()]


def list_maturity_buckets() -> List[str]:
    """Return every maturity bucket label defined in the reference table (alphabetical)."""
    with _ro_conn() as conn:
        cur = conn.execute("SELECT name FROM maturity_buckets ORDER BY name;")
        return [row[0] for row in cur.fetchall()]


# ---------------------------------------------------------------------------
# Core fact-retrieval utilities
# ---------------------------------------------------------------------------

def get_amount(company_name: str, report_date: str, bucket_name: str) -> float:
    """Fetch the numeric balance (in millions USD) for *one* bucket.

    Raises
    ------
    ValueError – when the requested triple cannot be found in the DB.
    """
    with _ro_conn() as conn:
        cur = conn.execute(
            """
            SELECT sb.amount
            FROM   security_balances sb
            JOIN   reports r        ON sb.report_id  = r.report_id
            JOIN   companies c      ON r.company_id  = c.company_id
            JOIN   maturity_buckets m ON sb.bucket_id = m.bucket_id
            WHERE  c.name       = ?
              AND  r.report_date = ?
              AND  m.name       = ?
            LIMIT 1;
            """,
            (company_name, report_date, bucket_name),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No amount found for ({company_name}, {report_date}, {bucket_name})."
            )
        return float(row[0])


# ---------------------------------------------------------------------------
# Numeric helpers – force the agent to do some computation steps.
# ---------------------------------------------------------------------------

def calculate_percentage(part: float, whole: float, decimals: int = 1) -> str:
    """Return `part / whole` formatted as a percentage string with given precision."""
    if whole == 0:
        raise ZeroDivisionError("Cannot compute a percentage with a zero denominator.")
    pct = (part / whole) * 100
    fmt = f"{pct:.{decimals}f}%"
    return fmt


def get_total_marketable_securities(company_name: str, report_date: str) -> float:
    """Convenience wrapper for the *total marketable securities* bucket."""
    return get_amount(company_name, report_date, "total marketable securities")


def get_percentage_of_bucket(company_name: str, report_date: str, bucket_name: str, decimals: int = 1) -> str:
    """High-level helper that chains two DB reads and one arithmetic step."""
    part = get_amount(company_name, report_date, bucket_name)
    whole = get_total_marketable_securities(company_name, report_date)
    return calculate_percentage(part, whole, decimals)


# ---------------------------------------------------------------------------
# Distractor / non-essential utilities (increase search space)
# ---------------------------------------------------------------------------

def get_random_financial_quote() -> str:
    """Return a random (and irrelevant) motivational finance quote."""
    quotes = [
        "Price is what you pay. Value is what you get.",
        "Know what you own, and know why you own it.",
        "Investing should be more like watching paint dry or watching grass grow.",
    ]
    return random.choice(quotes)


def get_average_balance_for_bucket(bucket_name: str) -> float:
    """Return the *average* balance across all companies and dates for a bucket.

    This function is deliberately included as a plausible distraction.  It is
    *not* required to answer the benchmark question.
    """
    with _ro_conn() as conn:
        cur = conn.execute(
            """
            SELECT AVG(sb.amount)
            FROM   security_balances sb
            JOIN   maturity_buckets m ON sb.bucket_id = m.bucket_id
            WHERE  m.name = ?;
            """,
            (bucket_name,),
        )
        row = cur.fetchone()
        return float(row[0]) if row and row[0] is not None else 0.0
