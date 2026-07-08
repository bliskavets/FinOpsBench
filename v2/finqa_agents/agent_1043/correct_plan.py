import argparse
from tools import (
    get_goodwill_balance,
    compute_absolute_change,
    convert_change_to_percentage,
)

# ---------------------------------------------------------------------------
# correct_plan.py
# ---------------------------------------------------------------------------
# This script demonstrates the *intended* multi-hop chain of tool calls needed
# to answer the question:
#     "What is the percentage increase in the balance of goodwill from 2016 to 2017?"
#
# The plan is:
#   1. Retrieve Cadence’s goodwill balance for 2016.
#   2. Retrieve Cadence’s goodwill balance for 2017.
#   3. Compute the absolute change (2017 – 2016).
#   4. Convert that absolute change into a percentage of the 2016 balance.
#   5. Round to one decimal place and emit the answer with a "%" symbol.
# ---------------------------------------------------------------------------

def main() -> str:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    # Step 1 – fetch balances using the database-backed tool.
    balance_2016 = get_goodwill_balance(2016)
    balance_2017 = get_goodwill_balance(2017)

    # Step 2 – compute the absolute change.
    abs_change = compute_absolute_change(balance_2016, balance_2017)

    # Step 3 – translate that into a percentage increase relative to 2016.
    pct_increase = convert_change_to_percentage(balance_2016, abs_change)

    # Step 4 – format the result.
    pct_increase_rounded = round(pct_increase, 1)
    answer_str = f"{pct_increase_rounded}%"  # e.g., "16.3%"

    # Persist the answer so the evaluation harness can pick it up.
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer_str)

    return answer_str


if __name__ == "__main__":
    main()
