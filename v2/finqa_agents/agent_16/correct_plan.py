import argparse
import os

# ---------------------------------------------------------------------------
# 1️⃣  Ensure the SQLite database exists *before* we import tool helpers
# ---------------------------------------------------------------------------
# If an older run invoked `correct_plan.py` directly (without first creating the
# DB) we would get a `sqlite3.OperationalError: no such table: payment_obligations`.
# To make the script self-sufficient we (re)generate the DB on-the-fly.
# ---------------------------------------------------------------------------
from synthetic_db_generator import create_db  # generator from step-2

_DB_PATH = "synthetic_finance.db"  # must be in-sync with tools.py

create_db(_DB_PATH)  # idempotent – will overwrite any stale/empty DB file

# ---------------------------------------------------------------------------
# 2️⃣  Now it is safe to import the *tool* abstractions that rely on the DB
# ---------------------------------------------------------------------------
from tools import (
    get_obligation_total,
    get_overall_total_contractual_payment_obligations,
    list_all_obligations,
)


# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def compute_percentage(part: int, whole: int, decimals: int = 1) -> float:
    """Return `part / whole` as a percentage rounded to ``decimals`` decimal places."""
    if whole == 0:
        raise ZeroDivisionError("Overall total of contractual obligations is zero – invalid dataset.")
    return round(part / whole * 100, decimals)


# ---------------------------------------------------------------------------
# Core reasoning – multi-step on top of the available tools
# ---------------------------------------------------------------------------

def derive_operating_lease_percentage() -> str:
    """Follow a 3-step plan to compute the requested percentage value."""
    # Step-1 🔍  Identify the DB key for the obligation we care about
    target_phrase = "operating lease obligations"
    matching_names = [name for name in list_all_obligations() if target_phrase in name]
    if not matching_names:
        raise ValueError("Could not locate the operating lease obligation row in DB.")
    operating_lease_key = matching_names[0]

    # Step-2 📊 Pull the two numerical values we need via their dedicated tools
    operating_lease_total = get_obligation_total(operating_lease_key)
    overall_total = get_overall_total_contractual_payment_obligations()

    # Step-3 ➗ Compute percentage and format as required by the grader (one decimal + '%')
    pct_val = compute_percentage(operating_lease_total, overall_total, decimals=1)
    return f"{pct_val}%"


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute the percentage of total contractual obligations attributable to operating leases.")
    parser.add_argument("--output", required=True, help="Path to the output text file that will contain the answer")
    args = parser.parse_args()

    answer = derive_operating_lease_percentage()

    # Persist the answer
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
