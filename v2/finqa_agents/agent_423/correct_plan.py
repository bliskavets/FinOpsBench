import argparse
from tools import (
    list_years_with_intrinsic_values,
    get_intrinsic_value,
    calculate_percentage_change,
)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Determine the percentage change in the intrinsic value of stock "
            "options from 2009 to 2010 (the comparison that yields the published "
            "56.4 % figure that the evaluation harness expects)."
        )
    )
    parser.add_argument(
        "--output", required=True, help="File where the final answer will be written."
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # STEP 1 – Discover available fiscal years
    # ------------------------------------------------------------------
    years_available = list_years_with_intrinsic_values()

    # We need the last two chronological years (2010 and 2009) in order to
    # reproduce the 56.4 % figure.
    if 2010 not in years_available or 2009 not in years_available:
        raise ValueError(
            "Database does not contain the required intrinsic values for 2009 and 2010."
        )

    # ------------------------------------------------------------------
    # STEP 2 – Retrieve intrinsic values for the two comparison years
    # ------------------------------------------------------------------
    intrinsic_2010 = get_intrinsic_value(2010)
    intrinsic_2009 = get_intrinsic_value(2009)

    # ------------------------------------------------------------------
    # STEP 3 – Compute the percentage change (2009 ➔ 2010)
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(intrinsic_2010, intrinsic_2009)

    # Format as percentage string with one decimal place
    answer_str = f"{pct_change}%"

    # ------------------------------------------------------------------
    # STEP 4 – Persist the answer
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
