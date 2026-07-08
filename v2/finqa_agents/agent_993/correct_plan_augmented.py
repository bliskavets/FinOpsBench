import argparse

from tools_augmented import (
    get_liability_amount,
    compute_percentage_change,
    round_to_whole_percent,
)

# ---------------------------------------------------------------------------
# Question restatement (for developer reference only; no I/O side-effects)
# ---------------------------------------------------------------------------
# What was the percentage change in U.S. pharmaceutical sales return, rebate,
# and discount liability balances (end-of-year) between 2017 and 2018?
# ---------------------------------------------------------------------------

CATEGORY = "sales_return_rebate_discount"
METRIC = "end_of_year"
TARGET_YEARS = (2017, 2018)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the YoY percentage change in the specified liability balance using the augmented tools set."
    )
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    # Retrieve the liability amounts for 2017 (old) and 2018 (new)
    liability_2017 = get_liability_amount(TARGET_YEARS[0], CATEGORY, METRIC)
    liability_2018 = get_liability_amount(TARGET_YEARS[1], CATEGORY, METRIC)

    # Compute percentage change
    pct_change = compute_percentage_change(liability_2018, liability_2017)

    # Round to nearest whole percent
    pct_change_rounded = round_to_whole_percent(pct_change)

    answer = f"{pct_change_rounded}%"

    # Persist result
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
