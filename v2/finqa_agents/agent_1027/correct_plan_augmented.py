import argparse
from typing import List

# Import augmented toolset
from tools_augmented import (
    list_years_with_quarterly_msr_data,
    list_quarters_available_for_year,
    get_year_end_msr_value,
    calculate_average,
)

# ----------------------------------------------------------------------------
# Helper functions – implement the multi-hop reasoning chain step-by-step
# ----------------------------------------------------------------------------

def _filter_target_years(years: List[int]) -> List[int]:
    """Return the subset consisting of 2010 and 2011 (if present)."""
    wanted = {2010, 2011}
    return [y for y in years if y in wanted]


def _ensure_q4_exists(year: int) -> None:
    """Raise an error if the database does not contain Q4 data for *year*."""
    quarters = list_quarters_available_for_year(year)
    if 4 not in quarters:
        raise RuntimeError(f"Year-end (Q4) MSR value missing for {year} – cannot proceed.")


def main(output_path: str):
    # Step 1 – discover which calendar years have *any* MSR data
    available_years = list_years_with_quarterly_msr_data()

    # Step 2 – keep only the two years relevant to the question
    relevant_years = _filter_target_years(available_years)
    if set(relevant_years) != {2010, 2011}:
        raise RuntimeError("Database does not include both 2010 and 2011 MSR records.")

    # Step 3 – confirm that Q4 data exists for each target year
    for yr in relevant_years:
        _ensure_q4_exists(yr)

    # Step 4 – obtain the *year-end* (Q4) MSR fair-value figures
    q4_values = [get_year_end_msr_value(yr) for yr in relevant_years]

    # Step 5 – compute the arithmetic average and round to the nearest whole million
    avg_value = round(calculate_average(q4_values))

    # Step 6 – emit the answer
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(str(avg_value))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the average MSR fair value for 2010 & 2011 using augmented tools."
    )
    parser.add_argument("--output", required=True, help="Destination file for the answer.")
    args = parser.parse_args()

    main(args.output)
