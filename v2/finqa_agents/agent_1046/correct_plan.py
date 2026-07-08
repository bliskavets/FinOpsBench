import argparse
from tools import (
    get_restricted_stock_fair_value,
    calculate_percentage_increase,
    format_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute the increase observed in the weighted-average grant-date "
            "fair value of Humana’s restricted stock awards between 2006 and 2007 "
            "using the provided tool functions."
        )
    )
    parser.add_argument(
        "--output",
        required=True,
        help="File where the computed answer should be written.",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Fetch the two yearly values through the database-access tool.
    # ------------------------------------------------------------------
    value_2006 = get_restricted_stock_fair_value(2006)
    value_2007 = get_restricted_stock_fair_value(2007)

    if value_2006 is None or value_2007 is None:
        raise RuntimeError("Missing fair-value data for one of the required years.")

    # ------------------------------------------------------------------
    # 2. Compute the percentage change from 2006 → 2007.
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_increase(value_2006, value_2007)

    # ------------------------------------------------------------------
    # 3. Format the result exactly as expected (two decimals + % sign).
    # ------------------------------------------------------------------
    answer = format_percentage(pct_change, decimals=2)

    # ------------------------------------------------------------------
    # 4. Persist the answer for the evaluation harness.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
