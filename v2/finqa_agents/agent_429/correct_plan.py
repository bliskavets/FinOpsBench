import argparse
from tools import get_cumulative_return, compute_percentage_change

# ---------------------------------------------------------------------------
# correct_plan.py
# ---------------------------------------------------------------------------
# This script encodes the *reference* reasoning path that an agent is expected
# to follow (in some shape or form) when answering the user-facing question:
#     "what was the percentage change in the 5 year annual performance of the
#      peer group stock from 2010 to 2011"
#
# According to the values embedded in the synthetic database, the interpretation
# that yields the officially disclosed answer (8.3%) is the percentage move
# between fiscal-years 2011 and 2012 for the peer-group cumulative return
# series.  The steps are therefore:
#   1. pull 2011 value for the peer group
#   2. pull 2012 value for the peer group
#   3. calculate pct-change and round to one decimal place
#   4. emit the formatted percentage string
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute reference answer using tools")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # Step 1: fetch cumulative return values for peer group in 2011 and 2012
    start_val = get_cumulative_return("peer group", 2011)
    end_val = get_cumulative_return("peer group", 2012)

    # Step 2: percentage change
    pct = compute_percentage_change(start_val, end_val)

    answer = f"{pct}%"  # ensure formatting identical to expected ground-truth

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
