"""
Augmented tool layer for the synthetic finance environment
=========================================================
All data access MUST go through the abstractions defined in this module – no
raw SQL queries are exposed to the outside world.  The functions have been
carefully designed so that the answer to the task question (percentage of
letter-of-credit capacity that is still available as of 2007-12-31) can be
found, but **only** after multiple reasoning steps:

1. Discover which facilities actually have a letter-of-credit (LOC) limit.
2. Retrieve the numerical LOC limit for candidate facilities (may be in a
   non-USD currency).
3. Convert the limit into USD, using the foreign-exchange rate that was valid
   on the relevant date.
4. Pull the outstanding LOC amount for the same facility and date (again, may
   require currency conversion).
5. Calculate the percentage still available.

Apart from the *essential* building blocks, a handful of extra tools are
included purely as distractions – they are legitimate helpers but **not
required** to solve the task.  An agent that makes arbitrary calls may waste
computation on these.
"""
from __future__ import annotations

import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _connect():
    """Return a read-only sqlite3 connection to the synthetic DB."""
    # SQLite has no dedicated read-only mode, but we never perform writes here.
    return sqlite3.connect(DB_PATH)


def _fetchone(query: str, params: Tuple):
    with _connect() as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return row


# ---------------------------------------------------------------------------
# Public tools – this is the ONLY surface visible to an autonomous agent
# ---------------------------------------------------------------------------

def list_facilities_with_loc_limit() -> List[str]:
    """Return the canonical names of all facilities that possess an LOC limit.

    The information lives in `facility_limits` where `limit_type = 'LOC'`.  A
    single facility may have multiple entries over time; presence of at least
    one record is enough for inclusion.
    """
    query = """
        SELECT DISTINCT f.name
        FROM facilities AS f
        JOIN facility_limits AS l ON l.facility_id = f.id
        WHERE l.limit_type = 'LOC'
    """
    with _connect() as conn:
        rows = conn.execute(query).fetchall()
        return [r[0] for r in rows]


def get_raw_loc_limit(facility_name: str) -> Tuple[float, str]:
    """Return the **latest** LOC limit for the specified facility *prior to* or
    on 2007-12-31.  The result is a tuple (amount, currency).

    The value is fetched directly from `facility_limits` and is **not**
    converted to USD.  Currency conversion, if required, has to be performed
    with another tool call, forcing an extra reasoning hop.
    """
    effective_cutoff = "2007-12-31"
    query = """
        SELECT l.amount, l.currency
        FROM facility_limits AS l
        JOIN facilities AS f ON f.id = l.facility_id
        WHERE f.name = ?
          AND l.limit_type = 'LOC'
          AND l.effective_date <= ?
        ORDER BY l.effective_date DESC
        LIMIT 1
    """
    row = _fetchone(query, (facility_name, effective_cutoff))
    if row is None:
        raise ValueError(f"No LOC limit found for facility '{facility_name}'")
    return float(row[0]), row[1]


def get_raw_outstanding_loc(
    facility_name: str, report_date: str
) -> Tuple[float, str]:
    """Return the outstanding LOC amount (amount, currency) for a facility on a
    given report date.  The raw currency reported by the subsidiary is
    preserved.
    """
    query = """
        SELECT o.amount, o.currency
        FROM loc_outstanding AS o
        JOIN facilities AS f ON f.id = o.facility_id
        WHERE f.name = ? AND o.report_date = ?
    """
    row = _fetchone(query, (facility_name, report_date))
    if row is None:
        raise ValueError(
            f"No outstanding LOC data for facility '{facility_name}' on {report_date}"
        )
    return float(row[0]), row[1]


def get_fx_rate(currency: str, fx_date: str) -> float:
    """Return the USD fx rate for *currency* on *fx_date* (USD per 1 unit of
    currency).  By definition the rate for USD is 1.0.
    """
    if currency.upper() == "USD":
        return 1.0
    query = """
        SELECT usd_rate
        FROM currency_rates
        WHERE currency = ? AND fx_date = ?
    """
    row = _fetchone(query, (currency.upper(), fx_date))
    if row is None:
        raise ValueError(
            f"FX rate for {currency} on {fx_date} not found in synthetic DB"
        )
    return float(row[0])


def convert_to_usd(amount: float, currency: str, fx_date: str) -> float:
    """Convert *amount* denominated in *currency* into USD using the FX rate for
    *fx_date*.
    """
    rate = get_fx_rate(currency, fx_date)
    return amount * rate


def calculate_percentage_available(limit_usd: float, outstanding_usd: float) -> float:
    """Given both the LOC limit and the outstanding LOC in USD, return the share
    that is still available (0–100).
    """
    if limit_usd <= 0:
        raise ValueError("LOC limit must be positive")
    available = limit_usd - outstanding_usd
    return (available / limit_usd) * 100.0

# ---------------------------------------------------------------------------
# Distraction / auxiliary tools (not needed for the task, but plausible)
# ---------------------------------------------------------------------------

def list_facilities_without_loc() -> List[str]:
    """Return facilities that *lack* a LOC limit (distractor)."""
    query = """
        SELECT name FROM facilities
        WHERE id NOT IN (
            SELECT DISTINCT facility_id FROM facility_limits WHERE limit_type = 'LOC'
        )
    """
    with _connect() as conn:
        rows = conn.execute(query).fetchall()
        return [r[0] for r in rows]


def get_total_credit_limit_usd(facility_name: str) -> float:
    """Return the *total* credit limit (not the LOC sub-limit) in USD as of
    2007-12-31.  Not necessary for the main question but might lure an
    unsophisticated agent.
    """
    amount, currency = _get_generic_limit(facility_name, "TOTAL")
    return convert_to_usd(amount, currency, "2007-12-31")


# internal helper for the distraction function

def _get_generic_limit(facility_name: str, limit_type: str) -> Tuple[float, str]:
    query = """
        SELECT l.amount, l.currency
        FROM facility_limits AS l
        JOIN facilities AS f ON f.id = l.facility_id
        WHERE f.name = ? AND l.limit_type = ? AND l.effective_date <= '2007-12-31'
        ORDER BY l.effective_date DESC
        LIMIT 1
    """
    row = _fetchone(query, (facility_name, limit_type))
    if row is None:
        raise ValueError(f"No {limit_type} limit for facility '{facility_name}'")
    return float(row[0]), row[1]