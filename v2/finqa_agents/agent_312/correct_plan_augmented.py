import argparse
from tools_augmented import year_end_balance, calculate_percentage_increase, format_percentage


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage increase in the year-end balance between 2009 and 2010 using augmented tools."
    )
    parser.add_argument("--output", required=True, help="File where the answer string will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Retrieve the relevant year-end (Q4) balances.
    # ------------------------------------------------------------------
    bal_2009 = year_end_balance(2009)  # balance in thousands of dollars
    bal_2010 = year_end_balance(2010)

    # ------------------------------------------------------------------
    # 2. Calculate the percentage increase.
    # ------------------------------------------------------------------
    pct_increase = calculate_percentage_increase(bal_2009, bal_2010, precision=4)

    # ------------------------------------------------------------------
    # 3. Format as a user-friendly percentage string with two decimals.
    # ------------------------------------------------------------------
    answer = format_percentage(pct_increase, decimals=2)

    # ------------------------------------------------------------------
    # 4. Persist result so the evaluation harness can verify it.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()