"""tools_augmented.py
A richer set of high-level helper functions that sit on top of the augmented
`synthetic_finance.db`.  A subset of these functions are strictly necessary to
obtain the correct answer (core category discovery → individual look-ups → sum),
while several others furnish extra – potentially misleading – information.
"""

import sqlite3
from functools import lru_cache
from typing import Dict, List, Tuple

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent directly)
# ---------------------------------------------------------------------------


@lru_cache(maxsize=1)
def _get_connection() -> sqlite3.Connection:
    """Return a cached *read-only* sqlite connection to the synthetic DB."""
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True, check_same_thread=False)


# ---------------------------------------------------------------------------
# Public tool functions (visible to the agent)
# ---------------------------------------------------------------------------


def list_cash_flow_categories(core_only: bool = False) -> List[str]:
    """Retrieve the list of cash-flow category *codes*.

    Args:
        core_only: When True, only categories that belong to the primary
                    statement of cash flows (operating / investing / financing)
                    are returned.  When False (default) the full set of
                    categories – including taxes, dividends, acquisitions, … –
                    is produced.

    Returns: A list of category codes ordered alphabetically.
    """
    conn = _get_connection()
    cur = conn.cursor()
    if core_only:
        cur.execute(
            "SELECT code FROM cash_flow_categories WHERE is_core = 1 ORDER BY code;"
        )
    else:
        cur.execute("SELECT code FROM cash_flow_categories ORDER BY code;")
    return [row[0] for row in cur.fetchall()]


def get_cash_flow_amount(year: int, category_code: str) -> int:
    """Return the *signed* amount (USD millions) for a single category / year."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT v.amount
          FROM cash_flow_values AS v
          JOIN cash_flow_categories AS c ON c.id = v.category_id
         WHERE v.year = ? AND c.code = ?;
        """,
        (year, category_code),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No cash-flow entry found for year={year}, category='{category_code}'."
        )
    return row[0]


def get_category_description(category_code: str) -> str:
    """Return the human-readable description for a category code."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT description FROM cash_flow_categories WHERE code = ?;", (category_code,)
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown category code '{category_code}'.")
    return row[0]


def compute_total_cash_flow(year: int) -> int:
    """Sum *all* categories for the given year (core + non-core).

    NOTE: This figure is *not* equivalent to the net change in cash that appears
    on the statement of cash flows.  It includes secondary categories such as
    dividends, taxes and acquisition-related flows and therefore should be
    interpreted with caution.
    """
    total = 0
    for code in list_cash_flow_categories(core_only=False):
        total += get_cash_flow_amount(year, code)
    return total


def get_yearly_adjustment_notes(year: int) -> List[Tuple[str, int]]:
    """Return notes and their individual impact from the `adjustments` table.

    The data is *irrelevant* for computing the net cash change but might be
    useful for other analyses.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT note, impact FROM adjustments WHERE year = ? ORDER BY note;", (year,)
    )
    return [(row[0], row[1]) for row in cur.fetchall()]


def sum_cash_flows(year: int, category_codes: List[str]) -> int:
    """Convenience helper: sum the cash-flow amounts for a specified subset."""
    return sum(get_cash_flow_amount(year, code) for code in category_codes)

# ---------------------------------------------------------------------------
# Alias kept for parity with the minimal tool-set (helps in migrations)
# ---------------------------------------------------------------------------


def calculate_net_change_in_cash(year: int) -> int:  # pragma: no cover
    """Return the net change using *only* core categories (operating + investing + financing)."""
    return sum_cash_flows(year, list_cash_flow_categories(core_only=True))
