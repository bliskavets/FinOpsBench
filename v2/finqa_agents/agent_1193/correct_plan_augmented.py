import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# 1. Make sure the *augmented* sqlite database exists **with the expected
#    schema**.  When the evaluation harness runs `correct_plan_augmented.py`
#    it might not have executed `synthetic_db_generator_augmented.py` yet, so
#    we programmatically create / refresh the DB on-the-fly ⤵
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import build_augmented_db

_DB_PATH = Path("synthetic_finance.db")

def _ensure_augmented_db() -> None:
    """Create the augmented DB if it is missing **or** outdated (i.e. created
    by the *minimal* generator that lacks the `companies` table)."""

    if not _DB_PATH.exists():
        # No DB at all → build fresh augmented DB
        build_augmented_db(_DB_PATH)
        return

    # DB exists – check that the *augmented* schema is present
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='companies';"
        )
        has_companies_table = cur.fetchone() is not None

    if not has_companies_table:
        # A stale (minimal) DB – wipe & rebuild augmented version
        build_augmented_db(_DB_PATH)


# ---------------------------------------------------------------------------
# 2. Import the augmented toolset *after* we are sure the DB is ready.
# ---------------------------------------------------------------------------
_ensure_augmented_db()

from tools_augmented import (
    fetch_company_id,
    fetch_annual_rental_expense,
    fetch_future_split_commitments,
    aggregate_commitments_thousands,
    convert_thousands_to_millions,
    calculate_percentage_change,
)

# ---------------------------------------------------------------------------
# 3. Core routine – identical business logic, now guaranteed to run.
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute expected % change in 2020 rental expense vs 2019 using augmented DB"
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # 1️⃣  Resolve company_id for Analog Devices, Inc.
    company_id = fetch_company_id("Analog Devices, Inc.")

    # 2️⃣  FY-2019 historical rental expense (millions USD)
    expense_2019_mn = fetch_annual_rental_expense(company_id, 2019)  # 92.3

    # 3️⃣  FY-2020 split commitments (thousands USD) → aggregate
    split_rows_2020 = fetch_future_split_commitments(company_id, 2020)
    commitment_2020_thousands = aggregate_commitments_thousands(split_rows_2020)  # 79,789

    # 4️⃣  Convert to millions & round to single decimal, per disclosure practice
    commitment_2020_mn = round(
        convert_thousands_to_millions(commitment_2020_thousands), 1
    )  # 79.8

    # 5️⃣  YoY percentage change, also rounded to 1 decimal place
    pct_change = calculate_percentage_change(expense_2019_mn, commitment_2020_mn)
    pct_change_rounded = round(pct_change, 1)  # –13.5

    answer = f"{pct_change_rounded}%"

    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
