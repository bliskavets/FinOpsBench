"""tools_augmented.py

A richer collection of *callable tools* that sit on top of the augmented
SQLite database produced by `synthetic_db_generator_augmented.py`.
Each public function is a *tool* that the language-model agent may invoke
via the smol-agents Tool-Calling interface.

The design goal is to force the agent to chain together several tool
calls in order to compute the final answer, while also providing a few
distractor tools that look plausible yet are not required for the
optimal solution path.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Tuple

###############################################################################
# Internal helpers (NOT exposed to the agent)                                 #
###############################################################################

_DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _run_query(sql: str, params: Tuple = ()) -> List[Tuple]:
    """Execute a read-only SQL statement and return all rows."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows


###############################################################################
# Public tools                                                                #
###############################################################################

def list_all_known_asset_aliases() -> List[str]:
    """Return *every* alias contained in the `asset_aliases` table.

    Primarily a distractor – calling this dumps a long list that the
    agent then has to parse – but it can also be used to discover valid
    aliases.
    """
    rows = _run_query("SELECT alias FROM asset_aliases ORDER BY alias")
    return [r[0] for r in rows]


def canonical_asset_name(alias_or_name: str) -> str:
    """Resolve **any** alias to its canonical asset name.

    If the input string is already the canonical name, it is returned
    unchanged. Raises ValueError if the alias is unknown.
    """
    # First try an exact match in canonical names
    rows = _run_query(
        "SELECT canonical_name FROM assets WHERE canonical_name = ?",
        (alias_or_name,),
    )
    if rows:
        return rows[0][0]

    # Then look in aliases table
    rows = _run_query(
        "SELECT a.canonical_name\n           FROM asset_aliases AS aa\n           JOIN assets AS a ON a.asset_id = aa.asset_id\n          WHERE aa.alias = ?",
        (alias_or_name,),
    )
    if not rows:
        raise ValueError(f"Unknown asset alias: '{alias_or_name}'")
    return rows[0][0]


def asset_id_from_name(canonical_name: str) -> int:
    """Return the `asset_id` for the given canonical name."""
    rows = _run_query(
        "SELECT asset_id FROM assets WHERE canonical_name = ?",
        (canonical_name,),
    )
    if not rows:
        raise ValueError(f"Canonical asset not found: '{canonical_name}'")
    return rows[0][0]


def year_end_period_id(fiscal_year: int) -> int:
    """Return the `period_id` corresponding to the *year-end* (Dec-31) of `fiscal_year`."""
    label = f"december 31 {fiscal_year}"
    rows = _run_query(
        "SELECT period_id FROM reporting_periods WHERE fiscal_year = ? AND period_label = ?",
        (fiscal_year, label),
    )
    if not rows:
        raise ValueError(f"Reporting period not found for {label}")
    return rows[0][0]


def fetch_reported_amount(canonical_asset_name_: str, period_id: int) -> float:
    """Return the `amount` (in billions) for a given asset & period id."""
    asset_id = asset_id_from_name(canonical_asset_name_)
    rows = _run_query(
        "SELECT amount FROM asset_reports WHERE asset_id = ? AND period_id = ?",
        (asset_id, period_id),
    )
    if not rows:
        raise ValueError(
            f"No amount recorded for asset '{canonical_asset_name_}' and period_id={period_id}"
        )
    return rows[0][0]


###############################################################################
# Small numeric helper utilities – also available as tools                    #
###############################################################################

def compute_difference(later_amount: float, earlier_amount: float) -> float:
    """Return *(later − earlier)* rounded to one decimal place."""
    return round(later_amount - earlier_amount, 1)


def format_financial_delta(value: float) -> str:
    """Pretty-print a delta per the report’s convention (e.g. '-.1')."""
    txt = f"{value:.1f}"
    if txt.startswith("-0."):
        txt = txt.replace("-0.", "-.")
    elif txt.startswith("0."):
        txt = txt.replace("0.", ".")
    return txt


###############################################################################
# Additional *distractor* tools (not needed for the optimal plan)             #
###############################################################################

def quarterly_average_amount(alias_or_name: str, fiscal_year: int) -> float:
    """Compute the *average* amount over the three interim quarters (Mar, Jun, Sep).

    Absolutely *not* required for the target question, but included to
    tempt the unwary agent.
    """
    alias = alias_or_name
    canonical = canonical_asset_name(alias)
    asset_id = asset_id_from_name(canonical)

    quarter_labels = [
        f"march 31 {fiscal_year}",
        f"june 30 {fiscal_year}",
        f"september 30 {fiscal_year}",
    ]
    rows = _run_query(
        "SELECT amount FROM asset_reports ar\n           JOIN reporting_periods rp ON rp.period_id = ar.period_id\n          WHERE ar.asset_id = ? AND rp.period_label IN (?,?,?)",
        (asset_id, *quarter_labels),
    )
    if not rows:
        raise ValueError("Quarterly data not found – maybe wrong year or alias?")
    return round(sum(r[0] for r in rows) / len(rows), 2)
