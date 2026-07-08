import argparse
from tools import get_expense_movement, calculate_prior_year_amount

CATEGORY_KEY = "occupancy_facility_depreciation"  # same key used when building the DB
TARGET_YEAR = 2008  # we have movement info for 2008 vs 2007


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    # Step 1: fetch the 2008 movement data for the expense category
    movement = get_expense_movement(CATEGORY_KEY, TARGET_YEAR)
    increase_mn = movement["increase_mn"]
    increase_pct = movement["increase_pct"]

    # Step 2: compute the 2007 (prior-year) amount using the helper tool
    amount_2007 = calculate_prior_year_amount(increase_mn, increase_pct)

    # The question asks for the total amount in millions of dollars; provide as plain integer
    answer_str = str(int(round(amount_2007)))

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer_str)


if __name__ == "__main__":
    main()