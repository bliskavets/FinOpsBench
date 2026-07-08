import argparse
from tools_augmented import (
    get_average_investment_balance,
    get_period_end_investment_balance,
    compute_ratio_rounded,
)


def main():
    """Compute the 2017 ratio of AFS investment securities (period-end / average).

    The script relies exclusively on the public tools exposed in
    tools_augmented.py.  No direct SQL queries are made here — everything is
    retrieved via the helper abstractions so that the logic mirrors the path an
    autonomous agent is expected to follow.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        required=True,
        help="Path to a text file where the answer will be written",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Fetch input numbers via the provided tools
    # ------------------------------------------------------------------
    year = 2017
    category = "AFS"  # Available-for-sale investment securities

    average_balance = get_average_investment_balance(year, category)
    period_end_balance = get_period_end_investment_balance(year, category)

    # ------------------------------------------------------------------
    # 2. Compute the desired ratio, rounded to three decimals
    # ------------------------------------------------------------------
    ratio = compute_ratio_rounded(period_end_balance, average_balance, decimals=3)

    # ------------------------------------------------------------------
    # 3. Persist the result for the evaluation harness
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(str(ratio))


if __name__ == "__main__":
    main()
