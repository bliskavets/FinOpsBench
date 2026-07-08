import argparse

from tools import (
    get_switching_centers_space,
    get_warehouses_space,
    compute_ratio,
)

# -----------------------------------------------------------------------------
# correct_plan.py (Step 4)
# -----------------------------------------------------------------------------
# This script represents the *oracle* reasoning chain that an agent is expected
# to reproduce by calling the tools exposed in tools.py.
#
# Target question:
#     "what is the ratio of the warehouse space to the switching centers in
#      square feet"
#
# The answer accepted by the benchmark is 2.6 – i.e. the switching-center space
# divided by the warehouse space (1,300,000 ÷ 500,000 = 2.6).
#
# Reasoning chain encoded below:
#   1. Fetch switching-center square footage via get_switching_centers_space()
#   2. Fetch warehouse square footage via get_warehouses_space()
#   3. Compute the ratio with compute_ratio(numerator, denominator)
#   4. Format to a single decimal place and write to the output file specified
#      by --output.
# -----------------------------------------------------------------------------

def solve() -> str:
    switching_sqft = get_switching_centers_space()
    warehouse_sqft = get_warehouses_space()
    ratio = compute_ratio(switching_sqft, warehouse_sqft)
    # Ensure the formatting is exactly one decimal place as expected
    return f"{ratio:.1f}"


def main():
    parser = argparse.ArgumentParser(description="Compute the required ratio.")
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    answer = solve()
    with open(args.output, "w") as f:
        f.write(answer)

    # Also return the answer so the function can be reused programmatically
    return answer


if __name__ == "__main__":
    main()
