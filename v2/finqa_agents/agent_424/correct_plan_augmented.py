import argparse
import os

# ---------------------------------------------------------------------------
# Step-0  –  Ensure we are working with the **augmented** database schema
# ---------------------------------------------------------------------------
# During previous executions a *simpler* version of the database (lacking the
# `subsidiary_id` column) might already exist on disk.  When the tools try to
# query that outdated file we hit the error:
#     sqlite3.OperationalError: no such column: subsidiary_id
# To make the plan idempotent we (re)generate the database **before** any tool
# is imported.  The augmented generator will drop and recreate all tables so it
# is safe to call it every run.
DB_PATH = os.environ.get("SYNTH_DB_PATH", "synthetic_finance.db")

from synthetic_db_generator_augmented import generate_database  # noqa: E402  (after comment block)

generate_database(DB_PATH)

# ---------------------------------------------------------------------------
# Now that the database is guaranteed to have the *correct* schema we can
# import the tool layer that opens it in read-only mode.
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402
    list_years_in_range,
    list_non_us_subsidiary_ids,
    get_earnings_for_subsidiary_year,
    compute_average_millions,
)


# ---------------------------------------------------------------------------
# Main computation logic – identical to previous revision except that we first
# rebuilt the DB so the column exists.
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute average undistributed earnings (2010–2012) for all non-U.S. subsidiaries using augmented tools."
    )
    parser.add_argument("--output", required=True, help="File path to write the answer.")
    args = parser.parse_args()

    # 1. Fiscal years of interest
    years = list_years_in_range(2010, 2012)  # → [2010, 2011, 2012]

    # 2. IDs for foreign subsidiaries
    foreign_sub_ids = list_non_us_subsidiary_ids()

    # 3. Consolidate undistributed earnings per year
    yearly_totals = []
    for yr in years:
        total_for_year = 0.0
        for sid in foreign_sub_ids:
            try:
                amount = get_earnings_for_subsidiary_year(sid, yr)
            except ValueError:
                # If a particular subsidiary has no record for that year we
                # simply ignore it.
                continue
            total_for_year += amount
        yearly_totals.append(total_for_year)

    # 4. Average over the three years, round to one decimal
    average_earnings = compute_average_millions(yearly_totals)

    answer = f"{average_earnings:.1f}\n"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
