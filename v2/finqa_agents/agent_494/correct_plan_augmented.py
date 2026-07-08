import argparse

# Import the richer toolset built for the augmented DB
from tools_augmented import (
    get_category_id,
    get_fiscal_year_id,
    get_earnings_amount,
    compute_ratio,
    format_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Solve: What percent of OTHER income for 2010 is represented by Interest Income? (Augmented DB)"
    )
    parser.add_argument("--output", required=True, help="Path where the computed answer will be written.")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1. Resolve the human-readable labels to their internal IDs
    # ---------------------------------------------------------------------
    interest_cat_id = get_category_id("interest_income")
    total_cat_id = get_category_id("total")
    fy2010_id = get_fiscal_year_id(2010)

    # ---------------------------------------------------------------------
    # 2. Fetch the monetary amounts (in millions of USD)
    # ---------------------------------------------------------------------
    interest_2010_amt = get_earnings_amount(interest_cat_id, fy2010_id)
    total_2010_amt = get_earnings_amount(total_cat_id, fy2010_id)

    # ---------------------------------------------------------------------
    # 3. Compute the un-rounded ratio & then format appropriately
    # ---------------------------------------------------------------------
    ratio_raw = compute_ratio(interest_2010_amt, total_2010_amt)  # gives float like 15.88785…
    answer = format_percentage(ratio_raw, decimals=1)  # "15.9%"

    # ---------------------------------------------------------------------
    # 4. Persist the answer for the grader
    # ---------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()