import argparse
from pathlib import Path

# ---------------------------------------------------------------------------
# Ensure the *augmented* SQLite database is present.  If the file is missing
# (for example when the workspace is freshly created) we build it on-the-fly so
# that the helper  functions in `tools_augmented.py` can run without errors.
# ---------------------------------------------------------------------------
import synthetic_db_generator_augmented

AUGMENTED_DB_PATH = Path("synthetic_database_augmented.db")

def _ensure_augmented_db_exists() -> None:
    if not AUGMENTED_DB_PATH.exists():
        synthetic_db_generator_augmented.create_db(AUGMENTED_DB_PATH)


# ---------------------------------------------------------------------------
# Import the richer toolset built for the augmented environment
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_categories_by_classification,
    get_balance_for_category_on_date,
    get_total_cash_and_investments,
    calculate_percentage,
)


# ---------------------------------------------------------------------------
# MAIN SOLUTION LOGIC
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # 1. Make sure the SQLite file exists so that the imported tools can connect.
    _ensure_augmented_db_exists()

    # 2. The question asks:
    #       "what percentage of total cash and investments as of dec . 29 2012
    #        was comprised of available-for-sale investments?"
    #    Hence we need two raw numbers for the report date 2012-12-29.
    report_date = "2012-12-29"  # ISO format for Dec 29, 2012

    # 2a. (Unnecessary but demonstrative) – confirm that the category we need is
    #     indeed classified as an asset.
    asset_categories = list_categories_by_classification("asset")
    if "available-for-sale investments" not in asset_categories:
        raise RuntimeError("Required category missing from asset list – DB corrupt?")

    # 2b. Retrieve the balance for the part (available-for-sale investments)
    afs_balance = get_balance_for_category_on_date(
        "available-for-sale investments", report_date
    )

    # 2c. Retrieve the total cash & investments balance (denominator)
    total_cash_inv = get_total_cash_and_investments(report_date)

    # 3. Convert to percentage (rounded to nearest whole number per filing convention)
    answer = calculate_percentage(afs_balance, total_cash_inv, round_to_int=True)

    # 4. Persist answer so the evaluation harness can verify correctness
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
