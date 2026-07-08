import argparse

from tools_augmented import (
    get_quarter_id,
    list_periods_in_quarter,
    get_period_id,
    get_shares_purchased,
    get_total_shares_in_quarter,
    calculate_percentage,
)

"""
correct_plan_augmented.py

This script demonstrates how one can combine the higher-level abstractions made
available in tools_augmented.py to compute the answer to the disclosure-based
question:

    "For the fourth quarter of 2016 what was the total number of shares
    purchased in December?"

The disclosure expects the December figure expressed as a percentage of the
entire quarter’s purchases.  According to the embedded (synthetic) data the
correct answer is "34%".

The augmented database stores the information in a fully normalised form.  We
therefore have to navigate several hops:

1. Look-up the internal surrogate key for Q4-2016 (quarters → id).
2. Examine what periods exist within that quarter (periods → label) – a guard
   step confirming that December is indeed present.
3. Retrieve the period.id for the December row using its month abbreviation.
4. Pull the raw *shares_purchased* integer for that period.
5. Obtain the total shares purchased for the quarter (prefer the pre-computed
   total row, fall back to summing if it did not exist).
6. Convert the pair of integers into a percentage string via the dedicated
   helper.
7. Persist the result to the path passed via the --output CLI flag so that the
   grader can compare it with the agent’s answer.
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Destination file for the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Resolve the quarter’s primary-key ID (Q4-2016 → id)
    # ------------------------------------------------------------------
    q4_2016_id = get_quarter_id(year=2016, quarter=4)

    # ------------------------------------------------------------------
    # 2) Sanity-check that a December period exists for this quarter
    # ------------------------------------------------------------------
    period_labels = [lbl.lower() for lbl in list_periods_in_quarter(q4_2016_id)]
    if not any(lbl.startswith("dec") for lbl in period_labels):
        raise RuntimeError("December data is missing for Q4-2016 – cannot compute answer.")

    # ------------------------------------------------------------------
    # 3) Obtain the surrogate period.id for December within Q4-2016
    # ------------------------------------------------------------------
    dec_pid = get_period_id(q4_2016_id, month_abbr="Dec")

    # ------------------------------------------------------------------
    # 4) Fetch the raw share count for that period
    # ------------------------------------------------------------------
    dec_shares = get_shares_purchased(dec_pid)

    # ------------------------------------------------------------------
    # 5) Fetch total quarter share purchases (uses explicit total row if present)
    # ------------------------------------------------------------------
    total_q4_shares = get_total_shares_in_quarter(q4_2016_id)

    # ------------------------------------------------------------------
    # 6) Translate into human-readable percentage (rounded)
    # ------------------------------------------------------------------
    answer = calculate_percentage(dec_shares, total_q4_shares, rounded=True)

    # ------------------------------------------------------------------
    # 7) Persist the result
    # ------------------------------------------------------------------
    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
