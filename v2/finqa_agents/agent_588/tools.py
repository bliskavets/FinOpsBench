"""tools.py
A collection of high-level helper functions ("tools") that an agent can call
in order to reason about the synthetic finance database and ultimately answer
questions about accumulated other comprehensive income (AOCI).

Each tool is deliberately coarse-grained and human-readable.  The agent is NOT
exposed to raw SQL; instead it interacts with simple Python callables that
encapsulate the database logic.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional

_DB_NAME = "synthetic_finance.db"

###############################################################################
# Internal utility (NOT intended to be called by the agent directly)
###############################################################################

def _query_single_value(component_name: str, year: int, db_path: Optional[Path] = None) -> float:
    """Fetch the `balance` for a given component & year from the SQLite DB.

    This helper hides all SQL details from the public tool interface.
    """
    db_file = db_path or Path(_DB_NAME)
    conn = sqlite3.connect(db_file)
    cur = conn.cursor()

    cur.execute(
        """
        SELECT b.balance
        FROM components c
        JOIN balances b ON b.component_id = c.id
        WHERE lower(c.name) = lower(?) AND b.year = ?
        """,
        (component_name, year),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"No balance found for component '{component_name}' and year {year}.")
    return float(row[0])

###############################################################################
# PUBLIC TOOLS – these are the functions the agent will see.
###############################################################################

def get_accumulated_other_comprehensive_income(year: int) -> float:
    """Return the reported AOCI balance for the specified fiscal year (millions)."""
    return _query_single_value("accumulated other comprehensive income", year)


def get_unrecognized_prior_service_and_actuarial_losses(year: int) -> float:
    """Return the balance for unrecognized prior service cost & actuarial losses (millions).

    NOTE: This value is typically negative, reflecting a reduction to equity.
    """
    return _query_single_value(
        "unrecognized prior service cost and unrecognized gain/ ( loss ) in actuarial assumptions",
        year,
    )


def calculate_aoci_without_unrecognized(year: int) -> float:
    """Compute what AOCI *would have been* if unrecognized costs/losses were excluded.

    Formula: hypothetical_AOCI = reported_AOCI - (unrecognized_losses)  # negative minus negative
    """
    reported = get_accumulated_other_comprehensive_income(year)
    unrecognized = get_unrecognized_prior_service_and_actuarial_losses(year)
    return reported - unrecognized


def percent_higher_with_exclusion(year: int) -> float:
    """Return the percentage by which AOCI would be higher *without* the unrecognized costs.

    The percentage is rounded to two decimal places.
    """
    reported = get_accumulated_other_comprehensive_income(year)
    hypothetical = calculate_aoci_without_unrecognized(year)
    percent = (hypothetical - reported) / reported * 100
    # Two-decimal precision mirrors common financial disclosure rules.
    return round(percent, 2)
