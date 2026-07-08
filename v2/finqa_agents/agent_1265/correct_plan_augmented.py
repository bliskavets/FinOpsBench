import argparse
from pathlib import Path
from typing import List

# Import ONLY the tools – no raw SQL
from tools_augmented import (
    get_years_for_metric,
    get_state_local_percentage_by_year,
    get_active_healthcare_trend_change,
    compute_rate_delta,
)


###############################################################################
# Helper logic specific to the *augmented* environment
###############################################################################

def _select_relevant_years() -> List[int]:
    """Return the three-year window that should be averaged.

    Strategy
    --------
    1. Ask the DB which year the *active* health-care trend change became
       effective.  Per data generation script this is 2003.
    2. Build the inclusive window [effective_year-2, effective_year].
    3. Validate that *all* those years actually have the target metric stored.
    """
    hc_change = get_active_healthcare_trend_change()
    eff_year = hc_change["effective_year"]  # e.g. 2003
    window = [eff_year - 2, eff_year - 1, eff_year]

    # Sanity-check the metric availability.  We purposefully perform the check
    # through the public tool `get_years_for_metric` instead of inline logic.
    available_years = set(get_years_for_metric("state_local_after_federal"))
    missing = [y for y in window if y not in available_years]
    if missing:
        raise RuntimeError(f"State/local tax data missing for years: {missing}")

    return window


def _average_percentages(years: List[int]) -> float:
    """Fetch and average the state & local tax *percentages* for the given years."""
    values = [get_state_local_percentage_by_year(y) for y in years]
    return sum(values) / len(values)


def compute_answer() -> str:
    """Multi-hop computation mirroring the reasoning chain:

        1. Determine the relevant 3-year window using the *effective* health-
           care trend change year.
        2. Average the state/local tax percentages for that window.
        3. Compute the delta between the new and old health-care trend rates
           *via the dedicated tool* (extra hop).
        4. Divide the average by that delta to convert the percentage figure
           into the requested *millions* value.
        5. Round to one decimal place and return as a string.
    """
    years = _select_relevant_years()
    avg_pct = _average_percentages(years)

    hc = get_active_healthcare_trend_change()
    delta = compute_rate_delta(hc["old_rate"], hc["new_rate"])
    if delta == 0:
        raise ZeroDivisionError("Health-care trend delta is zero – cannot divide.")

    result_millions = avg_pct / delta
    return f"{round(result_millions, 1)}"


def main():
    parser = argparse.ArgumentParser(description="Correct plan (augmented) – compute the final answer.")
    parser.add_argument("--output", required=True, help="File path to write the answer.")
    args = parser.parse_args()

    answer = compute_answer()
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
