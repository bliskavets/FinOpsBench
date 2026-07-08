import argparse
import os

# Step 0: Ensure the synthetic database is present *before* we import any
# tool that relies on it.  We do this by importing the function that
# *creates* the DB and calling it unconditionally.  Because the creator
# script uses "DROP TABLE IF EXISTS", calling it multiple times is
# idempotent and therefore safe.
from synthetic_db_generator import create_database  # type: ignore

# The tools module exposes the helper functions **and** the canonical path
# of the SQLite database file (DB_PATH).  It must be imported *after* the
# DB is guaranteed to exist.
from tools import (
    DB_PATH,
    get_fair_value_for_loans_held_for_sale,
    compute_percentage_growth,
)

###############################################################################
# Utility helpers
###############################################################################

def format_percentage(value: float) -> str:
    """Pretty-print a float as a percentage, trimming superfluous zeros.

    Examples
    --------
    >>> format_percentage(56.25)
    '56.25%'
    >>> format_percentage(12.0)
    '12%'
    """
    formatted = f"{value:.2f}"
    if "." in formatted:
        formatted = formatted.rstrip("0").rstrip(".")
    return formatted + "%"

###############################################################################
# Main execution logic (the *correct plan*)
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the growth rate of LOCOM loans held-for-sale from 2009 to 2010."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Make sure the SQLite DB with the required table & rows exists.
    # ---------------------------------------------------------------------
    # We recreate the DB every run.  The function is idempotent and cheap.
    create_database(DB_PATH)

    # ---------------------------------------------------------------------
    # 2️⃣  Fetch the fair values for the two years of interest via tools.
    # ---------------------------------------------------------------------
    fair_value_2009 = get_fair_value_for_loans_held_for_sale("2009")
    fair_value_2010 = get_fair_value_for_loans_held_for_sale("2010")

    # ---------------------------------------------------------------------
    # 3️⃣  Compute the percentage growth.
    # ---------------------------------------------------------------------
    growth_rate = compute_percentage_growth(fair_value_2009, fair_value_2010)

    # ---------------------------------------------------------------------
    # 4️⃣  Format & persist the answer.
    # ---------------------------------------------------------------------
    answer_str = format_percentage(growth_rate)

    with open(args.output, "w") as fh:
        fh.write(answer_str)


if __name__ == "__main__":
    main()
