import argparse
from tools_augmented import (
    list_series_for_entity,
    get_series_snapshot_value,
    compute_percentage_change,
)

"""
correct_plan_augmented.py
-------------------------
A reference implementation that solves the task –

    "what was the percentage cumulative total return for apple inc . for the five year period ended september 2018?"

– *using ONLY the public tools exposed in tools_augmented.py* (and therefore
available to an autonomous agent).

The solution purposefully follows a multi-hop path:

1. Identify an Apple-specific investment series that represents a 5-year total
   shareholder return (TSR).  We obtain the list of candidate series via
   `list_series_for_entity()` with a description filter of "5Y".
2. Among the candidates we select the series that actually has a snapshot on
   the base date "september2013" (the 3-year noise series starts in 2015 and
   therefore lacks such a snapshot).  This disambiguates the relevant record
   without leaking any table knowledge.
3. Retrieve the snapshot values for both the start (September-2013) and end
   (September-2018) of the 5-year horizon via `get_series_snapshot_value()`.
4. Feed the two numbers into `compute_percentage_change()` to get Apple’s
   cumulative total return.
5. Format the result as an integer percentage followed by the percent sign and
   write it to the required output file.
"""


def main(output_path: str):
    company_name = "apple inc ."
    start_label = "september2013"
    end_label = "september2018"

    # ------------------------------------------------------------------
    # STEP 1: Obtain all 5-Year investment series for Apple Inc.
    # ------------------------------------------------------------------
    series_candidates = list_series_for_entity(company_name, description_filter="5Y")
    if not series_candidates:
        raise RuntimeError("No 5Y series found for Apple Inc.")

    # ------------------------------------------------------------------
    # STEP 2: Choose the series that actually contains the required base
    #         snapshot (sept-2013).  This sidesteps the noise series that
    #         starts in 2015.
    # ------------------------------------------------------------------
    chosen_series_id = None
    for s_id, _desc in series_candidates:
        if get_series_snapshot_value(s_id, start_label) is not None:
            chosen_series_id = s_id
            break

    if chosen_series_id is None:
        raise RuntimeError("Could not find a valid 5Y series with the correct base date for Apple Inc.")

    # ------------------------------------------------------------------
    # STEP 3: Fetch the numeric values at start and end of the 5-year window
    # ------------------------------------------------------------------
    start_val = get_series_snapshot_value(chosen_series_id, start_label)
    end_val = get_series_snapshot_value(chosen_series_id, end_label)

    if start_val is None or end_val is None:
        raise RuntimeError("Missing snapshot values needed for computation.")

    # ------------------------------------------------------------------
    # STEP 4: Compute cumulative percentage return
    # ------------------------------------------------------------------
    pct_return = compute_percentage_change(start_val, end_val)

    # ------------------------------------------------------------------
    # STEP 5: Format answer as an integer percentage string (e.g. "259%")
    # ------------------------------------------------------------------
    answer = f"{int(round(pct_return))}%"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Reference solver using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to file where answer should be written")
    args = parser.parse_args()
    main(args.output)
