import argparse

from tools import (
    get_accruals_for_warranties_issued,
    calculate_percent_change,
    format_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Derive the percent change in accruals for warranties issued from 2011 to 2012 "
        "using the officially exposed tools."
    )
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    # --- Step 1: fetch required raw figures from the database via tools ---
    accruals_2012 = get_accruals_for_warranties_issued(2012)
    accruals_2011 = get_accruals_for_warranties_issued(2011)

    # --- Step 2: compute numeric percent change ---
    pct_value = calculate_percent_change(accruals_2012, accruals_2011)

    # --- Step 3: convert to a human-readable percentage string ---
    answer = format_percentage(pct_value)

    # --- Output the final answer ---
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()