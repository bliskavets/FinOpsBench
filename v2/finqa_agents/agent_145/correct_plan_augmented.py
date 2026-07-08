import argparse

from tools_augmented import (
    get_asset_amount,
    sum_category_assets,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Step 1 – fetch the AUS amount for Fixed Income in 2016 (numerator)
    fixed_income_2016 = get_asset_amount("Fixed Income", 2016)
    if fixed_income_2016 is None:
        raise RuntimeError("Fixed Income amount for 2016 not found in DB")

    # Step 2 – compute the total long-term AUS for 2016 (denominator)
    total_long_term_2016 = sum_category_assets("long_term", 2016)
    if total_long_term_2016 is None:
        raise RuntimeError("Long-term AUS total for 2016 could not be derived")

    # Step 3 – translate into percentage string (rounded to whole number)
    answer = calculate_percentage(fixed_income_2016, total_long_term_2016)

    # Persist the answer
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()