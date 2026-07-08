import argparse

from tools import (
    get_beginning_allowance_balance,
    calculate_percent_change,
)


def main():
    """Follow the correct multi-step plan to compute the requested percentage decline.

    Steps:
    1. Retrieve beginning-of-year balances for 2016 (previous year) and 2017 (current year)
       using the dedicated database tools.
    2. Use the generic percentage-change helper to compute the percent movement from 2016
       to 2017.  A negative sign indicates a decline.
    3. Round the result to one decimal place and append the percent sign according to the
       presentation in the financial statements (e.g., "-5.8%").
    4. Write the answer to the file supplied via --output so the autograder can read it.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to store the final answer")
    args = parser.parse_args()

    # Step 1: fetch balances
    bal_2016 = get_beginning_allowance_balance(2016)
    bal_2017 = get_beginning_allowance_balance(2017)

    # Step 2: compute percent change (decline is reflected by negative value)
    percent_decline = calculate_percent_change(bal_2016, bal_2017)

    # Step 3: format the answer
    answer = f"{percent_decline:.1f}%"

    # Step 4: persist
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
