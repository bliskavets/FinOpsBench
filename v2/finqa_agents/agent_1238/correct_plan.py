import argparse

# Import the high-level tools made available to the agent / planner
from tools import (
    get_current_maturities_amount,
    get_total_long_term_debt_amount,
    calculate_percentage,
)

###############################################################################
# Correct plan (non-agentic)                                                  #
###############################################################################
# Goal:  "what is the value of current maturities of long-term debt as a
#         percent of total long-term debt for the first column?"
#
# The answer can be obtained in three logical hops using the exposed tools:
#   1. Fetch the current-maturities amount (numerator).
#   2. Fetch the total long-term-debt amount (denominator).
#   3. Feed both numbers into the generic percentage helper.
#
# The calculate_percentage helper takes care of formatting (truncation toward
# zero and appending the % sign).  We leave decimal_places at its default (1)
# because the disclosed answer contains a single decimal place.
###############################################################################

def run_plan() -> str:
    """Execute the deterministic sequence of tool calls that yields the answer."""
    current_maturities = get_current_maturities_amount()      # Hop 1
    total_long_term    = get_total_long_term_debt_amount()    # Hop 2

    answer = calculate_percentage(current_maturities, total_long_term)  # Hop 3
    return answer


def main():
    parser = argparse.ArgumentParser(description="Solve the finance question via predefined tools")
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    final_answer = run_plan()

    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(final_answer)


if __name__ == "__main__":
    main()
