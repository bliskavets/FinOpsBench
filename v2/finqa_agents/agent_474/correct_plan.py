import argparse

# Import the high-level abstractions ("tools") made available to the agent
from tools import (
    get_cash_flow_amount,
    get_absolute_cash_flow_amount,
    compute_percentage,
)

###############################################################################
# Correct deterministic plan (no LLM, no agent)                               #
###############################################################################
# Question to solve (for human reference):
#   «As of December 31 2017, what was the percent of the net cash *used for
#     investing activities* to the net cash *provided by operating
#     activities*?»
#
# Plan (leverages the tools API):
#   1. Fetch the *operating* cash-flow amount for FY-2017.
#   2. Fetch the *investing* cash-flow amount for FY-2017 and take its
#      absolute value (because it is an out-flow, i.e. negative).
#   3. Compute the percentage: |investing| / operating × 100, rounded to one
#      decimal place.
#   4. Persist the formatted answer (e.g. "71.3%") to the path given via
#      --output.
###############################################################################

def main(output_path: str) -> None:
    # Step 1: operating cash provided in 2017 (positive value)
    operating_2017 = get_cash_flow_amount(2017, "operating")

    # Step 2: magnitude of cash *used* for investing activities in 2017
    investing_2017_abs = get_absolute_cash_flow_amount(2017, "investing")

    # Step 3: compute percentage with one-decimal precision
    answer = compute_percentage(investing_2017_abs, operating_2017, decimals=1)

    # Step 4: write answer to file
    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write(answer)


###############################################################################
# CLI entry-point                                                             #
###############################################################################
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the required percentage using high-level tools"
    )
    parser.add_argument(
        "--output", required=True, help="File where the answer will be stored"
    )
    args = parser.parse_args()

    main(args.output)
