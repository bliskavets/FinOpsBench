import argparse
from tools import (
    get_gross_reserve_for_year,
    calculate_percentage_change,
)

# -----------------------------------------------------------------------------
# This script shows the "reference" reasoning path an agent is expected to find
# when only the high-level tools (defined in tools.py) are available.
# -----------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # Step 1: obtain the gross reserve amounts for both years of interest
    reserve_2012 = get_gross_reserve_for_year(2012)  # 442.8
    reserve_2011 = get_gross_reserve_for_year(2011)  # 499.9

    # Step 2: compute the percentage change (2011 ➜ 2012)
    pct_change = calculate_percentage_change(reserve_2012, reserve_2011)

    # Step 3: format according to the expected presentation (one decimal place)
    answer = f"{pct_change:.1f}%"

    # Step 4: write the answer to disk so the evaluator can read it
    with open(args.output, "w") as fout:
        fout.write(answer)


if __name__ == "__main__":
    main()