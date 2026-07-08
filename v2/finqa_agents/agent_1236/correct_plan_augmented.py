import argparse
import os

# Ensure the *augmented* database (with the multi-table schema) exists **before**
# we attempt to query it via ``tools_augmented``.  If the file is missing *or*
# lacks the expected tables we (re)build it on-the-fly using the generator.

DB_PATH = "synthetic_finance.db"  # must stay in-sync with tools_augmented

# ---------------------------------------------------------------------------
# 1️⃣  Create / upgrade DB (idempotent operation)
# ---------------------------------------------------------------------------

try:
    # Import *after* setting PYTHONPATH correctly (if needed)
    import sqlite3
    from synthetic_db_generator_augmented import build_db  # type: ignore
except ImportError as e:  # pragma: no cover – should never happen
    raise SystemExit(f"💥  Could not import augmented DB generator: {e}")


def _db_has_categories(path: str) -> bool:
    """Quick sanity-check: does the DB already contain the *augmented* schema?"""
    if not os.path.exists(path):
        return False
    conn = sqlite3.connect(path)
    cur = conn.cursor()
    try:
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='categories';")
        present = cur.fetchone() is not None
    finally:
        conn.close()
    return present


# Build / upgrade the DB if necessary (safe to call even if it already exists)
if not _db_has_categories(DB_PATH):
    build_db(DB_PATH)

# ---------------------------------------------------------------------------
# 2️⃣  Now that the DB is guaranteed to be ready, import the *tools* wrapper
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_years_for_category,
    get_annual_amount,
    get_yoy_change,
    subtract,
)

# ---------------------------------------------------------------------------
# 3️⃣  Deterministic multi-hop plan to compute the 2010 amount
# ---------------------------------------------------------------------------

def compute_investing_cash_used_2010() -> int:
    """Return *net cash used* in investing activities for 2010 (millions USD)."""

    # Step-1 ➜ discover which *annual* rows exist for the investing category.
    investing_years = list_years_for_category("investing")  # e.g. [2011, 2012]
    if not investing_years:
        raise RuntimeError("No annual_amounts rows found for 'investing'.")

    earliest_year = investing_years[0]  # intentionally 2011 (2010 is missing)
    target_year = earliest_year - 1      # ➜ 2010

    # Step-2 ➜ amount for 2011
    amount_2011 = get_annual_amount("investing", earliest_year)

    # Step-3 ➜ YoY change 2010 → 2011 (positive number = increase)
    yoy_change = get_yoy_change("investing", target_year, earliest_year)

    # Step-4 ➜ back-solve 2010 value
    amount_2010 = subtract(amount_2011, yoy_change)

    return int(amount_2010)  # whole millions


# ---------------------------------------------------------------------------
# 4️⃣  CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Compute investing cash used (2010).")
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    answer = compute_investing_cash_used_2010()

    # Persist answer
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(str(answer))


if __name__ == "__main__":
    main()