import argparse
from tools import (
    get_proved_undeveloped_reserves,
    calculate_percentage,
)

# ---------------------------------------------------------------------------
# correct_plan.py
# ---------------------------------------------------------------------------
# This script shows – step-by-step – how an "ideal" agent could rely solely on
# the exposed TOOLS API to answer the question:
#   "As of December 31 2013 what was the percentage of the proved undeveloped
#    reserves in the US?"
#
# The logic deliberately mirrors the reasoning path that the agent is expected
# to discover:
#   1. Retrieve the 2013 proved-undeveloped reserve figure for the U.S.
#   2. Retrieve the comparable *total* figure for the same year.
#   3. Compute US / Total as a percentage and format it with no decimals.
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    YEAR = 2013

    # Step 1 – obtain numerator (U.S. proved-undeveloped reserves).
    us_reserves = get_proved_undeveloped_reserves(YEAR, "US")

    # Step 2 – obtain denominator (Total proved-undeveloped reserves).
    total_reserves = get_proved_undeveloped_reserves(YEAR, "Total")

    # Step 3 – convert to percentage (rounded to nearest integer).
    answer = calculate_percentage(us_reserves, total_reserves, decimals=0)

    # Persist result ---------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
