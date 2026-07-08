import sqlite3
from typing import Dict, List, Tuple

"""
Augmented tool-layer that exposes a higher-level, human-readable API on top of
`synthetic_finance.db` (created by `synthetic_db_generator_augmented.py`).  
The interface purposefully provides the information required to answer the
question, but it is disaggregated so that the agent must combine results from
multiple tool invocations (multi-hop reasoning).

Only *abstracted* SQL access is offered – an agent never sees raw SQL or table
names.  Some tools purposefully surface irrelevant data (derivatives &
guarantees) to increase the search space and difficulty.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper – obtain a read-only connection
# ---------------------------------------------------------------------------

def _conn():
    """Return a SQLite connection to the synthetic finance DB."""
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Lease-related TOOLS (useful for the correct answer)
# ---------------------------------------------------------------------------

def list_lease_categories() -> List[str]:
    """Return all lease commitment categories available (e.g. operating, capital)."""
    with _conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM lease_categories ORDER BY name;")
        return [r[0] for r in cur.fetchall()]


def list_lease_periods() -> List[str]:
    """Return the textual labels of all defined lease periods (chronological order)."""
    with _conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT label FROM lease_periods;")
        labels = [r[0] for r in cur.fetchall()]

    numeric = sorted([l for l in labels if l.isdigit()])
    others = [l for l in labels if not l.isdigit()]
    # Keep non-numeric (e.g. "thereafter") at the end for readability
    return numeric + others


def get_commitment_amount(category_name: str, period_label: str) -> float:
    """Return the commitment *amount* for a given category in a given period.

    Raises
    ------
    ValueError if either the category or the period label does not exist.
    """
    with _conn() as conn:
        cur = conn.cursor()
        # Resolve category ID
        cur.execute("SELECT id FROM lease_categories WHERE name = ?;", (category_name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown lease category '{category_name}'.")
        cat_id = row[0]

        # Resolve period ID
        cur.execute("SELECT id FROM lease_periods WHERE label = ?;", (period_label,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown lease period label '{period_label}'.")
        period_id = row[0]

        # Fetch amount
        cur.execute(
            """
            SELECT amount FROM lease_commitments
            WHERE category_id = ? AND period_id = ?;
            """,
            (cat_id, period_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No commitment data for category '{category_name}' in period '{period_label}'."
            )
        return float(row[0])


def list_commitments_for_category(category_name: str) -> List[Tuple[str, float]]:
    """Return a list of (period_label, amount) for the chosen category sorted chronologically."""
    with _conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM lease_categories WHERE name = ?;", (category_name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown lease category '{category_name}'.")
        cat_id = row[0]

        cur.execute(
            """
            SELECT lp.label, lc.amount
            FROM lease_commitments lc
            JOIN lease_periods lp ON lp.id = lc.period_id
            WHERE lc.category_id = ?;
            """,
            (cat_id,),
        )
        pairs = cur.fetchall()

    # Chronological ordering – numeric labels first
    numeric = [(l, a) for l, a in pairs if l.isdigit()]
    numeric.sort(key=lambda t: int(t[0]))
    non_numeric = [(l, a) for l, a in pairs if not l.isdigit()]
    return numeric + non_numeric


def get_total_commitments_for_category(category_name: str) -> float:
    """Sum and return the total commitment amount for the provided category."""
    with _conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM lease_categories WHERE name = ?;", (category_name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown lease category '{category_name}'.")
        cat_id = row[0]

        cur.execute(
            "SELECT SUM(amount) FROM lease_commitments WHERE category_id = ?;",
            (cat_id,),
        )
        total = cur.fetchone()[0]
        return float(total)

# ---------------------------------------------------------------------------
# Distraction / decoy tools – contain *true* but irrelevant information
# ---------------------------------------------------------------------------

def get_total_derivative_exposure() -> float:
    """Return the aggregated net market exposure of all derivative commitments."""
    with _conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT SUM(exposure) FROM derivative_commitments;")
        total = cur.fetchone()[0]
        return float(total or 0.0)


def get_largest_guarantee_max_obligation() -> Tuple[int, float]:
    """Return (guarantee_id, max_obligation) for the single largest guarantee."""
    with _conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, max_obligation
            FROM guarantees
            ORDER BY max_obligation DESC
            LIMIT 1;
            """
        )
        row = cur.fetchone()
        if row is None:
            return (None, 0.0)
        return (int(row[0]), float(row[1]))