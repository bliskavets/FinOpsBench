import argparse
from tools_augmented import (
    get_opening_balance,
    total_adjustments,
    calc_percentage_change,
)


def compute_goodwill_closing_balance(year: int) -> int:
    """Helper that reconstructs goodwill closing balance for a given year.

    Steps (explicitly broken out to demonstrate multi-hop reasoning):
        1. Obtain opening balance for the fiscal year.
        2. Obtain the *aggregate* of all in-year adjustment rows.
        3. Add them together to reach the closing balance figure.
    """
    opening = get_opening_balance("goodwill", year)
    adjustments_sum = total_adjustments("goodwill", year)
    closing = opening + adjustments_sum
    return closing


def main():
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented): compute % change in goodwill closing balance from 2015 to 2016."
    )
    parser.add_argument("--output", required=True, help="Destination file for the answer")
    args = parser.parse_args()

    # --- Step 1: derive closing balances for each year ---
    goodwill_2015 = compute_goodwill_closing_balance(2015)
    goodwill_2016 = compute_goodwill_closing_balance(2016)

    # --- Step 2: compute percentage change (old -> new) ---
    pct_change = calc_percentage_change(goodwill_2015, goodwill_2016)

    # --- Step 3: format answer with one decimal place and trailing percent sign ---
    answer = f"{pct_change:.1f}%"

    # --- Step 4: persist the answer so evaluation scripts can verify correctness ---
    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
