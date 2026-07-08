import argparse
from pathlib import Path
from typing import List

# Import augmented toolbox
from tools_augmented import (
    list_available_segments,
    list_goodwill_years_for_segment,
    get_goodwill_balance,
    compute_percentage_change,
)


def pick_segment_with_years(required_years: List[int]) -> str:
    """Return the *first* segment that contains goodwill balances for **all**
    years listed in *required_years*.
    The logic intentionally avoids hard-coding the segment name so that the
    routine first discovers what segments are present and only then chooses the
    one that satisfies the temporal coverage constraint.  In our specific data
    set this will yield "Trading & Investing", but the function keeps the
    procedure generic.
    """
    for seg in list_available_segments():
        years = set(list_goodwill_years_for_segment(seg))
        if all(yr in years for yr in required_years):
            return seg

    raise RuntimeError(
        "None of the segments contains goodwill balances for all required years"
    )


def main():
    """High-level plan (multi-hop):
    1. Discover what segments exist in the database.
    2. Pick a segment that has goodwill data for both 2012 and 2013.
    3. Retrieve the goodwill carrying values for those two years.
    4. Compute the percentage change (rounded).
    5. Emit the answer as a string with a percent sign.
    """

    target_years = [2012, 2013]

    # --------------------------------------------------------------
    # 1-2) Dynamic discovery & selection of the relevant segment
    # --------------------------------------------------------------
    segment = pick_segment_with_years(target_years)

    # --------------------------------------------------------------
    # 3) Fetch balances for the two fiscal years
    # --------------------------------------------------------------
    bal_2012 = get_goodwill_balance(segment, 2012)
    bal_2013 = get_goodwill_balance(segment, 2013)

    # --------------------------------------------------------------
    # 4) Compute percentage change.
    # --------------------------------------------------------------
    pct_change = compute_percentage_change(bal_2012, bal_2013)

    # --------------------------------------------------------------
    # 5) Format the final answer
    # --------------------------------------------------------------
    answer = f"{pct_change}%"

    # Output management per specification
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True, help="File to write the answer")
    args = parser.parse_args()
    args.output.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
