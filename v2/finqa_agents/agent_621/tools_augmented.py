import sqlite3
from pathlib import Path
from typing import List, Dict, Tuple

"""
Augmented toolset for interacting with the richer synthetic_finance.db that
is produced by synthetic_db_generator_augmented.py.

The goal of this module is two-fold:
1. Expose just enough functionality for an agent (or the deterministic
   correct_plan_augmented.py script) to arrive at the right answer via a
   multi-hop chain of tool invocations.
2. Offer *extra* capabilities and partial information that look attractive
   but are not strictly needed, thereby increasing the search space and
   making the environment more challenging.
"""

DEFAULT_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _get_ro_connection(db_path: Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Return a **read-only** SQLite connection to the synthetic DB."""
    if not db_path.exists():
        raise FileNotFoundError(
            f"Database file '{db_path}' not found – run the DB generator first."
        )

    # Open in immutable/read-only mode to prevent state tampering by the agent
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Core lease-related tools (sufficient for solving the task)
# ---------------------------------------------------------------------------

def list_lease_types() -> List[str]:
    """Return all distinct lease types that have disclosed payments (e.g. 'capital')."""
    conn = _get_ro_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT lease_type FROM lease_payments ORDER BY lease_type;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def list_year_buckets_for_lease_type(lease_type: str) -> List[str]:
    """Return all year buckets (ordered) for a given lease type."""
    conn = _get_ro_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT year_bucket FROM lease_payments WHERE lease_type = ? ORDER BY year_bucket;",
            (lease_type,),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_lease_payment(lease_type: str, year_bucket: str) -> float:
    """Return the disclosed payment amount (in millions) for the given tuple."""
    conn = _get_ro_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_millions
              FROM lease_payments
             WHERE lease_type = ? AND year_bucket = ?;
            """,
            (lease_type, year_bucket),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No payment data found for lease_type='{lease_type}', year_bucket='{year_bucket}'."
            )
        return float(row[0])
    finally:
        conn.close()


def get_asset_allocation_percentage(lease_type: str, asset_category: str) -> float:
    """Return the percent (e.g. 94.0) of the lease payments attributable to the asset category."""
    conn = _get_ro_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT allocation_percent
              FROM lease_asset_mix
             WHERE lease_type = ? AND asset_category = ?;
            """,
            (lease_type.lower(), asset_category.lower()),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No allocation info for lease_type='{lease_type}', asset_category='{asset_category}'."
            )
        return float(row[0])
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Convenience wrappers (optional but helpful)
# ---------------------------------------------------------------------------

def get_total_lease_payments(lease_type: str) -> float:
    """Aggregate the payments across all year buckets for the given lease type."""
    buckets = list_year_buckets_for_lease_type(lease_type)
    return sum(get_lease_payment(lease_type, b) for b in buckets)


def summarise_lease_payments() -> Dict[Tuple[str, str], float]:
    """Return a mapping {(lease_type, year_bucket): amount_millions}. Pure helper."""
    conn = _get_ro_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT lease_type, year_bucket, amount_millions FROM lease_payments;")
        return {(row[0], row[1]): row[2] for row in cur.fetchall()}
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Distractor / nice-to-have tools (NOT needed for the final answer)
# ---------------------------------------------------------------------------

def convert_millions_to_dollars(amount_millions: float) -> float:
    """Utility to expand a figure in millions to absolute US-dollar amount."""
    return amount_millions * 1_000_000


def list_supported_currencies() -> List[str]:
    """Return currencies present in the (irrelevant) exchange_rates table."""
    conn = _get_ro_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT currency FROM exchange_rates ORDER BY currency;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def convert_usd_to_currency(amount_usd: float, target_currency: str) -> float:
    """Convert a USD amount using a very simplistic spot FX rate table (for distraction)."""
    conn = _get_ro_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT usd_rate FROM exchange_rates WHERE currency = ?;",
            (target_currency.upper(),),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unsupported currency '{target_currency}'.")
        rate = float(row[0])
        return amount_usd / rate  # USD -> target currency
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Quick manual test
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print("Lease types available:", list_lease_types())
    print("Year buckets for 'capital':", list_year_buckets_for_lease_type("capital"))
    print("Total capital-lease payments (mm):", get_total_lease_payments("capital"))
    print(
        "Locomotive % of capital:",
        get_asset_allocation_percentage("capital", "locomotives"),
    )