import argparse
from datetime import datetime

import tools  # baseline toolset created in step 3

"""
correct_plan.py (baseline environment)
--------------------------------------
Uses the public tools defined in tools.py to recreate the reasoning
chain that leads to the final answer.

Steps implemented here (and therefore expected from an agent):

1. Retrieve the debt note(s) that carry a 3.25 % coupon using
   tools.get_notes_by_coupon.
2. (Defensive) – if more than one such note exists, select the one that
   was issued in January 2016 (per the scenario description).  The logic
   parses the ISO‐formatted issuance_date column.
3. Calculate the yearly interest expense for that note with
   tools.compute_yearly_interest.
4. Round to the nearest integer million and write it to the requested
   output path.
"""

TARGET_COUPON = 3.25
TARGET_YEAR = 2016
TARGET_MONTH = 1  # January


def pick_relevant_note(notes):
    """Given a list of notes, pick the one issued in January 2016.
    Falls back to the first element if the filter results in exactly one row
    already (which is the case in the baseline DB)."""
    if len(notes) == 1:
        return notes[0]

    jan_2016 = [
        n for n in notes
        if _is_same_year_month(n["issuance_date"], TARGET_YEAR, TARGET_MONTH)
    ]
    if not jan_2016:
        raise ValueError("Could not locate the January 2016 3.25 % note")
    return jan_2016[0]


def _is_same_year_month(date_str: str, year: int, month: int) -> bool:
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    return dt.year == year and dt.month == month


def main():
    parser = argparse.ArgumentParser(description="Compute yearly interest expense for the 3.25% note (baseline)")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written")
    args = parser.parse_args()

    # Step 1 – fetch candidate notes
    notes = tools.get_notes_by_coupon(TARGET_COUPON)
    if not notes:
        raise RuntimeError("No notes with coupon 3.25% found in DB; database generation must have failed.")

    # Step 2 – identify the correct one
    note = pick_relevant_note(notes)

    # Step 3 – compute yearly interest (in millions)
    interest = tools.compute_yearly_interest(note["principal_million"], note["coupon_rate_pct"])

    # Step 4 – integer answer expected by evaluation harness
    answer_str = str(int(round(interest)))

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
