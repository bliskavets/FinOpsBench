import argparse
from datetime import datetime

import tools_augmented as tools

"""
correct_plan_augmented.py
-------------------------
Derives the yearly interest expense (in millions) for the 3.25 % note
issued in January 2016 using ONLY the public functions exposed through
*tools_augmented.py*.

Reasoning chain implemented (multi-hop):
1. Fetch every issuance that happened in calendar year 2016 via
   tools.list_issuances_by_year.
2. From that list, select the issuance that occurred in January.
   (The scenario states the notes were issued "in January 2016"; the
   synthetic DB has exactly one such record — 2016-01-15.)
3. Retrieve all notes that belong to that issuance with
   tools.get_notes_for_issuance.
4. Inspect each note’s coupon using tools.get_coupon_rate until we find
   the one whose coupon equals 3.25 %.
5. Compute the yearly interest for that note with
   tools.compute_yearly_interest.
6. Round to the nearest integer and write the answer to the path
   provided via --output.
"""

TARGET_COUPON = 3.25
TARGET_YEAR = 2016
TARGET_MONTH = 1  # January
EPS = 1e-6  # floating comparison tolerance


def _is_same_month(date_str: str, year: int, month: int) -> bool:
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    return dt.year == year and dt.month == month


def locate_jan_2016_issuance():
    """Return the issuance-dict for January 2016 (raise if none/ambiguous)."""
    issuances = tools.list_issuances_by_year(TARGET_YEAR)
    jan = [i for i in issuances if _is_same_month(i["issuance_date"], TARGET_YEAR, TARGET_MONTH)]
    if not jan:
        raise RuntimeError("No January 2016 issuance found – DB setup inconsistent.")
    if len(jan) > 1:
        # Defensive: if multiple, pick earliest in January
        jan.sort(key=lambda x: x["issuance_date"])
    return jan[0]


def find_note_with_coupon(notes, target_coupon):
    """Return the first note whose attached coupon equals *target_coupon*."""
    for n in notes:
        rate = tools.get_coupon_rate(n["coupon_id"])
        if abs(rate - target_coupon) < EPS:
            n = dict(n)  # copy so we can augment with rate
            n["coupon_rate_pct"] = rate
            return n
    raise RuntimeError(f"No note with coupon {target_coupon}% found in selected issuance.")


def main():
    parser = argparse.ArgumentParser(description="Compute yearly interest for 3.25% January 2016 note (augmented)")
    parser.add_argument("--output", required=True, help="Path to file where answer will be written")
    args = parser.parse_args()

    # Step 1 & 2 – identify the correct issuance
    issuance = locate_jan_2016_issuance()

    # Step 3 – fetch its notes
    notes = tools.get_notes_for_issuance(issuance["id"])
    if not notes:
        raise RuntimeError("Selected issuance has no notes – DB corrupt.")

    # Step 4 – isolate the 3.25 % note
    note = find_note_with_coupon(notes, TARGET_COUPON)

    # Step 5 – compute yearly interest (millions)
    interest_mn = tools.compute_yearly_interest(note["principal_mn"], note["coupon_rate_pct"])

    # Step 6 – round and persist
    answer = str(int(round(interest_mn)))
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
