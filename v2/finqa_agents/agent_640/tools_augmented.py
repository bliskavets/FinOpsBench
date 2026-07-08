"""tools_augmented.py

A collection of high-level helper functions ("tools") that expose *task-oriented* 
capabilities to an agent.  The helpers deliberately hide all SQL details and return
Python primitives only.  They are designed so that an agent has to combine the
results from several calls (multi-hop reasoning) in order to compute the desired
answer.

NOTE:  All functions open the SQLite database in **read-only** mode.  The file is
       expected to be located next to this module under the fixed name
       ``synthetic_finance.db`` that is produced by
       ``synthetic_db_generator_augmented.py``.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

###############################################################################
# Internal helpers (NOT exposed to the agent)                                 #
###############################################################################

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _ro_conn() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the synthetic DB."""
    return sqlite3.connect(f"file:{_DB_PATH.as_posix()}?immutable=1", uri=True)


###############################################################################
# Public tools                                                                #
###############################################################################

def list_available_regions() -> List[str]:
    """Return the list of all region *names* present in the database."""
    with _ro_conn() as conn:
        cur = conn.execute("SELECT name FROM regions ORDER BY name;")
        return [row[0] for row in cur.fetchall()]


def fetch_region_metadata(region_name: str) -> Dict[str, str]:
    """Obtain metadata for a given region.

    Parameters
    ----------
    region_name : str
        The textual name of the region exactly as stored in the database
        (e.g. "u.s.").

    Returns
    -------
    Dict[str, str]
        {"id": <int>, "name": <str>, "code": <str>}
    """
    with _ro_conn() as conn:
        cur = conn.execute(
            "SELECT id, name, region_code FROM regions WHERE name = ?;", (region_name.lower(),)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Region '{region_name}' not found.")
        region_id, name, code = row
        return {"id": str(region_id), "name": name, "code": code}


def fetch_period_info(period_label: str) -> Dict[str, str]:
    """Return period id and year span for a given period label.

    Useful to transform a human label such as "2024-2028" into the underlying
    (id, start_year, end_year) triple required by other calls.
    """
    with _ro_conn() as conn:
        cur = conn.execute(
            "SELECT id, start_year, end_year FROM periods WHERE label = ?;", (period_label,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Period label '{period_label}' not found.")
        pid, start, end = row
        return {"id": str(pid), "start_year": str(start), "end_year": str(end)}


def fetch_total_benefit(region_id: int, period_id: int) -> float:
    """Return the *total* benefit payments for a region/period pair.

    Unlike the simpler toolkit, this version requires the caller to provide the
    *identifiers* obtained via other tools, enforcing an extra reasoning hop.
    """
    with _ro_conn() as conn:
        cur = conn.execute(
            """
            SELECT total_amount
            FROM benefit_payments
            WHERE region_id = ? AND period_id = ?;
            """,
            (region_id, period_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No benefit payment record for region_id={region_id}, period_id={period_id}."
            )
        return float(row[0])


def fetch_yearly_breakdown(region_name: str, start_year: int, end_year: int) -> List[Tuple[int, float]]:
    """Return a list of (year, amount) tuples for *every* year in the requested span.

    This includes both useful and potentially distracting information — it can
    be employed by an agent to *verify* calculations independently of the total
    figure.
    """
    with _ro_conn() as conn:
        cur = conn.execute(
            """
            SELECT ybb.year, ybb.amount
            FROM yearly_benefit_breakdown ybb
            JOIN benefit_payments bp       ON bp.id       = ybb.benefit_payment_id
            JOIN regions           r        ON r.id        = bp.region_id
            WHERE r.name = ? AND ybb.year BETWEEN ? AND ?
            ORDER BY ybb.year;
            """,
            (region_name.lower(), start_year, end_year),
        )
        return [(int(year), float(amount)) for year, amount in cur.fetchall()]


def fetch_asset_allocations(region_name: str) -> List[Tuple[str, float]]:
    """Return (asset_type, allocation_pct) pairs for the given region.

    This function is *unrelated* to the benefit-payment question but present in
    the toolkit to serve as a potential distraction pathway for less robust
    agents.
    """
    with _ro_conn() as conn:
        cur = conn.execute(
            """
            SELECT aa.asset_type, aa.allocation_pct
            FROM asset_allocations aa
            JOIN regions r ON r.id = aa.region_id
            WHERE r.name = ?
            ORDER BY aa.asset_type;
            """,
            (region_name.lower(),),
        )
        return [(asset_type, float(pct)) for asset_type, pct in cur.fetchall()]


###############################################################################
# Convenience wrappers (could be used by the *correct plan*)                  #
###############################################################################

def compute_average_benefit_per_year(region_name: str, period_label: str) -> float:
    """High-level helper that wires together the other tools to deliver the
    *average* annual benefit payments for the specified parameters.  This
    demonstrates a complete working path but is **not** strictly necessary for
    an agent — it may prefer to replicate the logic on its own.
    """
    region_meta = fetch_region_metadata(region_name)
    period_info = fetch_period_info(period_label)

    total = fetch_total_benefit(int(region_meta["id"]), int(period_info["id"]))
    start_year = int(period_info["start_year"])
    end_year = int(period_info["end_year"])
    num_years = end_year - start_year + 1
    return total / num_years
