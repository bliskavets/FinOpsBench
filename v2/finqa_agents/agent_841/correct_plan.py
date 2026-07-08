import argparse

from tools import (
    get_commercial_paper_balance,
    compute_percentage_change,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # 1. Retrieve the two year-end balances via the provided abstraction layer.
    balance_2008 = get_commercial_paper_balance(2008)
    balance_2007 = get_commercial_paper_balance(2007)

    # 2. Calculate the percentage change from 2007 ➔ 2008.
    pct_change = compute_percentage_change(balance_2008, balance_2007)

    # 3. For reporting, round to one decimal place and append the percent sign.
    answer = f"{round(pct_change, 1)}%"

    # 4. Persist answer for the evaluation harness.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
