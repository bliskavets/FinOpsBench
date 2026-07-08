import argparse

from tools import get_years_for_index, get_index_value

# ---------------------------------------------------------------------------
# This script contains the deterministic solution path that an *ideal* agent
# should eventually discover by chaining the available tools.  The reasoning
# we encode here mirrors the manual analysis performed when we produced the
# "initial_solution.py" in step-1, but it relies exclusively on the public
# tool API (tools.py) instead of hard-coded numbers.
# ---------------------------------------------------------------------------
# High-level reasoning that the code implements:
# 1. Identify the two relevant indices: "kbw_bank_index" and
#    "sp_financial_index".
# 2. Determine the set of calendar years where *both* indices have recorded
#    cumulative-return values (this guarantees the comparison is apples-to-apples).
# 3. The narrative in the report talks about a "five-year cumulative total
#    return" starting from the $100 investment on 31-Dec-2012.  The fifth year
#    after 2012 is 2015, therefore we compare the 2015 data points.  (Although
#    the table continues to 2017, the phrase "five-year cumulative" anchors the
#    analysis to 2015.)
# 4. Fetch the 2015 values for both indices using the helper tool
#    `get_index_value`.
# 5. Compute the ratio KBW / S&P-Financial and round to three decimals
#    (the precision used in the published answer).
# 6. Persist the answer in the file path supplied through the `--output` CLI
#    argument so that the test harness can read it.
# ---------------------------------------------------------------------------

INDEX_A = "kbw_bank_index"
INDEX_B = "sp_financial_index"
TARGET_YEAR = 2015  # explained in the reasoning above


def compute_ratio() -> str:
    """Return the ratio KBW / S&P-Financial for the TARGET_YEAR as a string."""

    # Safety check: make sure both indices actually have that year available.
    years_a = set(get_years_for_index(INDEX_A))
    years_b = set(get_years_for_index(INDEX_B))

    if TARGET_YEAR not in years_a or TARGET_YEAR not in years_b:
        raise ValueError(
            f"Year {TARGET_YEAR} is not available for one of the indices."
        )

    value_a = get_index_value(INDEX_A, TARGET_YEAR)
    value_b = get_index_value(INDEX_B, TARGET_YEAR)

    ratio = value_a / value_b
    return f"{ratio:.3f}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    answer = compute_ratio()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()