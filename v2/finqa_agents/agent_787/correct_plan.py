import argparse
from tools import (
    get_available_periods,
    get_shares_purchased_for_month,
    get_total_shares_purchased_q4_2016,
    calculate_percentage,
)

"""
correct_plan.py

This script demonstrates, step-by-step, how an agent could combine the available
high-level tools to compute the answer to the question:

    "For the fourth quarter of 2016 what was the total number of shares purchased in December?"

The requested output is not the raw share count but the proportion that the
December purchases represent relative to the total quarter, rounded to the
nearest whole percent.  According to the embedded data the correct result is
"34%".

The script purposefully follows a multi-hop path:

1. Discover the list of periods that exist (defensive programming – confirms the
   month we need is present).
2. Fetch the December share count using the provided abstraction.
3. Fetch the total quarterly share count.
4. Convert the two raw numbers into a percentage with the helper tool.
5. Persist the final answer to the path supplied via the --output CLI flag.
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File in which to store the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Make sure the desired period is available
    # ------------------------------------------------------------------
    periods = [p.lower() for p in get_available_periods()]
    if not any(p.startswith("dec") for p in periods):
        raise RuntimeError("December data missing; cannot compute answer.")

    # ------------------------------------------------------------------
    # 2) Obtain the December purchases
    # ------------------------------------------------------------------
    dec_shares = get_shares_purchased_for_month("Dec")  # returns int

    # ------------------------------------------------------------------
    # 3) Obtain the total Q4 purchases
    # ------------------------------------------------------------------
    total_q4_shares = get_total_shares_purchased_q4_2016()

    # ------------------------------------------------------------------
    # 4) Translate into a percentage (rounded to whole number)
    # ------------------------------------------------------------------
    answer = calculate_percentage(dec_shares, total_q4_shares, rounded=True)

    # ------------------------------------------------------------------
    # 5) Persist the result
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
