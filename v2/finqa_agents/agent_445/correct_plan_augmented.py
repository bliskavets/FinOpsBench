import argparse
from typing import List

# Import the higher-level helper functions that wrap access to the augmented DB
from tools_augmented import (
    list_all_fiscal_years,
    get_year_id,
    get_metric_id,
    fetch_metric_value,
    compute_average,
)


def filter_target_years(years: List[int]) -> List[int]:
    """Return exactly the fiscal years requested by the task: 2010, 2009 and 2008.

    The ordering is preserved so that the result is [2010, 2009, 2008].
    """
    targets = {2010, 2009, 2008}
    return [y for y in years if y in targets]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Discover which fiscal years are stored in the database.
    # ------------------------------------------------------------------
    all_years_available = list_all_fiscal_years()

    # ------------------------------------------------------------------
    # Step 2: Keep only the three years mentioned in the user question.
    # ------------------------------------------------------------------
    target_years = filter_target_years(all_years_available)
    expected = {2010, 2009, 2008}
    if set(target_years) != expected:
        raise RuntimeError("Augmented DB does not contain all required fiscal years.")

    # ------------------------------------------------------------------
    # Step 3: Resolve internal IDs for both the fiscal years and the metric.
    # ------------------------------------------------------------------
    year_ids = {yr: get_year_id(yr) for yr in target_years}
    eff_tax_metric_id = get_metric_id("effective_tax_rate")

    # ------------------------------------------------------------------
    # Step 4: Fetch the effective tax rate for each target year.
    # ------------------------------------------------------------------
    rates = []
    for yr in target_years:  # maintains desired order
        val = fetch_metric_value(year_ids[yr], eff_tax_metric_id)
        rates.append(val)

    # ------------------------------------------------------------------
    # Step 5: Compute the arithmetic mean rounded to one decimal place.
    # ------------------------------------------------------------------
    avg_rate = compute_average(rates)

    # ------------------------------------------------------------------
    # Step 6: Persist the answer so that the autograder can verify it.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(avg_rate))


if __name__ == "__main__":
    main()
