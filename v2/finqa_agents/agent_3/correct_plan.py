import argparse
from pathlib import Path

# Import the domain-specific helper tools built in step 3
from tools import (
    get_available_for_sale_investments,
    get_total_cash_and_investments,
    calculate_percentage,
)

# We also import the DB generator so that we can create the database on-the-fly
# if it does not yet exist.  This makes the script fully self-contained.
import synthetic_db_generator


def ensure_database_exists(db_path: Path) -> None:
    """Create the SQLite database if it is missing.

    The helper functions in `tools.py` expect the file `synthetic_database.db` to
    be present in the current working directory.  When this script is executed
    in a clean environment, that file may not exist yet.  To keep the solution
    robust, we (re)generate the tiny synthetic database if necessary.
    """
    if not db_path.exists():
        synthetic_db_generator.create_db(db_path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        required=True,
        help="Path to a file where the computed answer will be written",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Ensure the synthetic database is available for the helper tools
    # ------------------------------------------------------------------
    db_path = Path("synthetic_database.db")
    ensure_database_exists(db_path)

    # ------------------------------------------------------------------
    # 2. Fetch the raw numbers needed to answer the question
    # ------------------------------------------------------------------
    #   Question: "what percentage of total cash and investments as of dec . 29
    #              2012 was comprised of available-for-sale investments?"
    #   In other words:  available_for_sale_2012 / total_cash_inv_2012 * 100
    report_date = "2012-12-29"  # ISO representation of Dec 29 2012

    available_for_sale = get_available_for_sale_investments(report_date)
    total_cash_inv = get_total_cash_and_investments(report_date)

    # ------------------------------------------------------------------
    # 3. Convert the ratio into a human-readable percentage string
    # ------------------------------------------------------------------
    answer = calculate_percentage(available_for_sale, total_cash_inv, round_to_int=True)

    # ------------------------------------------------------------------
    # 4. Persist the answer so the evaluation harness can verify it
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
