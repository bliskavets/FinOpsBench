import argparse
from pathlib import Path

# ---------------------------------------------------------------------------
# Correct plan implementation for the *augmented* environment.
# ---------------------------------------------------------------------------
# The goal: calculate the percentage growth in the “benefit payments” category
# between calendar years 2011 and 2012.
# ---------------------------------------------------------------------------
# Steps we will take using ONLY the public tools in tools_augmented.py
#   1. Discover what calendar years exist in the DB            – list_available_years()
#   2. Translate calendar years → surrogate IDs                – get_year_id()
#   3. Translate category name  → surrogate ID                 – get_category_id()
#   4. Pull benefit-payment amounts via the (year_id, cat_id)  – get_benefit_amount_by_ids()
#   5. Compute percentage growth                               – calculate_percent_growth()
# ---------------------------------------------------------------------------

from tools_augmented import (
    list_available_years,
    get_year_id,
    get_category_id,
    get_benefit_amount_by_ids,
    calculate_percent_growth,
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Validate that the required calendar years are present
    # ------------------------------------------------------------------
    years = list_available_years()
    needed = {2011, 2012}
    if not needed.issubset(years):
        missing = needed - set(years)
        raise RuntimeError(f"Missing expected year(s) from DB: {missing}")

    # ------------------------------------------------------------------
    # 2) Resolve surrogate IDs for years and benefit category
    # ------------------------------------------------------------------
    year_id_2011 = get_year_id(2011)
    year_id_2012 = get_year_id(2012)

    benefit_cat_id = get_category_id("benefit payments")

    # ------------------------------------------------------------------
    # 3) Retrieve the raw benefit payment figures (in thousands)
    # ------------------------------------------------------------------
    payment_2011 = get_benefit_amount_by_ids(year_id_2011, benefit_cat_id)
    payment_2012 = get_benefit_amount_by_ids(year_id_2012, benefit_cat_id)

    # ------------------------------------------------------------------
    # 4) Compute percentage growth (two-decimal precision)
    # ------------------------------------------------------------------
    growth_pct = calculate_percent_growth(payment_2011, payment_2012)

    # ------------------------------------------------------------------
    # 5) Persist answer in the requested format
    # ------------------------------------------------------------------
    answer_str = f"{growth_pct}%"  # per original disclosure style

    Path(args.output).write_text(answer_str, encoding="utf-8")


if __name__ == "__main__":
    main()
