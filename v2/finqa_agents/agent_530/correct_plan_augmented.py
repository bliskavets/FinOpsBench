import argparse
from typing import List, Tuple

# Import the full augmented-tool layer ---------------------------------------
from tools_augmented import (
    search_instruments,
    list_available_metrics,
    get_metric_value,
    calculate_percentage_growth,
)


# ---------------------------------------------------------------------------
# Helper utilities used only inside this deterministic script
# ---------------------------------------------------------------------------

def _pick_target_instrument(candidates: List[Tuple[int, str]]) -> int:
    """Return the instrument_id that most likely represents the RSU grant-date
    fair-value series.  Our heuristic prefers names containing *grant* AND
    *fair value* (case-insensitive).  Fallback: first candidate.
    """
    for _id, name in candidates:
        lowered = name.lower()
        if "grant" in lowered and "fair value" in lowered:
            return _id
    # If none match the heuristic, default to the first result (should not
    # happen given how we generated the DB, but keeps the script robust).
    return candidates[0][0]


# ---------------------------------------------------------------------------
# Main deterministic pipeline ------------------------------------------------
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute the growth rate of RSU grant-date fair value per share from 2013 to 2014 using augmented tools."  # noqa: E501
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # 1) Locate the instrument that stores RSU grant-date fair values.
    rsu_candidates = search_instruments("RSU")  # List[(id, name)]
    if not rsu_candidates:
        raise RuntimeError("No instrument matching keyword 'RSU' found – DB corrupted?")
    instrument_id = _pick_target_instrument(rsu_candidates)

    # 2) Make sure the metric we need is available for that instrument.
    metrics = list_available_metrics(instrument_id)
    if "grant_fair_value_per_share" not in metrics:
        raise RuntimeError("Expected metric 'grant_fair_value_per_share' not present for chosen instrument.")

    # 3) Fetch the grant-date fair-value numbers for 2013 and 2014.
    val_2013 = get_metric_value(instrument_id, 2013, "grant_fair_value_per_share")
    val_2014 = get_metric_value(instrument_id, 2014, "grant_fair_value_per_share")

    # 4) Compute percentage growth (rounded to one decimal place).
    growth_rate = calculate_percentage_growth(val_2013, val_2014, precision=1)

    # 5) Persist result for the evaluation harness.
    with open(args.output, "w") as fout:
        fout.write(growth_rate)


if __name__ == "__main__":
    main()
