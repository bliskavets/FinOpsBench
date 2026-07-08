import argparse
from pathlib import Path

# Ensure that the *augmented* DB is created **before** we start pulling data.
# This fixes the runtime failure that happened when the file either did not
# exist or contained an old (non-augmented) schema.
from synthetic_db_generator_augmented import build_database

from tools_augmented import (
    find_category_id_by_alias,
    get_fy_cash_flow,
    magnitude,
    ratio,
)


DB_FILE = Path("synthetic_finance.db")


def ensure_db_built() -> None:
    """(Re-)build the augmented database so that the expected schema & data
    are guaranteed to be present.  Calling this function is idempotent: the
    existing file is removed and recreated from scratch every time.
    """
    build_database(DB_FILE)


def main() -> str:
    """Compute the ratio of cash *used* in investing vs. financing activities
    for FY-2005, rounded to two decimals.

    Steps
    -----
    1. Make sure the augmented database is freshly built.
    2. Resolve human-friendly aliases ("investing activities", etc.) to
       internal `category_id` values.
    3. Fetch the signed full-year cash-flow numbers for 2005.
    4. Convert them to magnitudes (absolute values).
    5. Divide investing by financing and round to 2 dp.
    """

    # ------------------------------------------------------------------
    # 1️⃣  Ensure DB exists & is up-to-date
    # ------------------------------------------------------------------
    ensure_db_built()

    # ------------------------------------------------------------------
    # 2️⃣  Alias –> category_id
    # ------------------------------------------------------------------
    investing_cat_id = find_category_id_by_alias("investing activities")
    financing_cat_id = find_category_id_by_alias("financing activities")

    # ------------------------------------------------------------------
    # 3️⃣  Pull signed FY-2005 numbers
    # ------------------------------------------------------------------
    investing_2005_signed = get_fy_cash_flow(2005, investing_cat_id)
    financing_2005_signed = get_fy_cash_flow(2005, financing_cat_id)

    # ------------------------------------------------------------------
    # 4️⃣  Magnitudes (absolute dollar amounts)
    # ------------------------------------------------------------------
    investing_2005 = magnitude(investing_2005_signed)
    financing_2005 = magnitude(financing_2005_signed)

    # ------------------------------------------------------------------
    # 5️⃣  Compute ratio & format
    # ------------------------------------------------------------------
    ratio_val = ratio(investing_2005, financing_2005, decimals=2)
    return f"{ratio_val:.2f}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=False, help="File to write the answer to")
    args = parser.parse_args()

    answer = main()
    print(answer)

    if args.output:
        Path(args.output).write_text(answer)
