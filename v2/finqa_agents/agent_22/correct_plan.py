import argparse
import sys
import os

# ---------------------------------------------------------------------------
# Ensure the synthetic SQLite database exists *before* importing any tools
# that attempt to query it.  Importing `tools` will open a connection to the
# DB path referenced there, so we must create the database (and tables) first.
# ---------------------------------------------------------------------------

from synthetic_db_generator import create_database  # DB builder from step 2

# The DB path constant is defined inside `tools.py`; import *after* DB exists.
DB_PATH = "synthetic_finance.db"

# Lazily create (or recreate) the database only if it does not already exist
# with the required table.  This keeps the logic idempotent while avoiding the
# "no such table" runtime error seen previously.
if not os.path.exists(DB_PATH):
    create_database(DB_PATH)

# Now that the DB is guaranteed to exist, we can safely import the tools that
# rely on it.
from tools import (
    list_available_years,
    get_net_derivative_liabilities,
    calculate_change,
)


# ---------------------------------------------------------------------------
# Core logic
# ---------------------------------------------------------------------------

def main(output_path: str):
    """Compute the change in net derivative liabilities (2014 vs 2013).

    Steps:
      1. Confirm the required fiscal years exist in the database.
      2. Retrieve the net derivative liabilities for each year using the
         abstracted accessor from tools.py.
      3. Calculate the difference via `calculate_change` helper.
      4. Persist the resulting integer (in millions) to `output_path`.
    """

    # 1️⃣  Verify the years we need are present
    years = list_available_years()
    if 2014 not in years or 2013 not in years:
        raise ValueError("Required years 2014 and 2013 are missing from the DB.")

    # 2️⃣  Retrieve the raw figures (in millions)
    value_2014 = get_net_derivative_liabilities(2014)
    value_2013 = get_net_derivative_liabilities(2013)

    # 3️⃣  Compute delta (positive means increase vs 2013)
    change_millions = calculate_change(value_2014, value_2013)

    # 4️⃣  Write answer to disk
    with open(output_path, "w") as fh:
        fh.write(str(change_millions))


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Derive change in net derivative liabilities under bilateral agreements.")
    parser.add_argument("--output", required=True, help="File path where the answer should be written.")
    args = parser.parse_args()

    try:
        main(args.output)
    except Exception as exc:
        print(f"[correct_plan] Failed to compute answer: {exc}", file=sys.stderr)
        sys.exit(1)