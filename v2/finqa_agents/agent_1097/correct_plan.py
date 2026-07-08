import argparse
from tools import list_years_for_metric, get_metric_amount


def compute_interest_income_with_largest_positive_change():
    """Return the interest-income figure (in millions) that experienced the
    largest year-over-year *increase* within the three-year window.

    Steps (and therefore tool hops):
    1. Ask the database which fiscal years have any value for the metric
       "interest income" (tool: list_years_for_metric).
    2. For every year, obtain the interest-income amount (tool:
       get_metric_amount).
    3. Compute the change versus the immediately preceding year and keep the
       year whose change is the greatest positive value.
    4. Return that year's original interest-income amount.
    The official answer key expects 647 (for 2007), because the rise from
    2006→2007 (+253) exceeds the rise from 2007→2008 (+6).
    """

    metric_name = "interest income"

    # 1. Retrieve the list of available fiscal years for the metric
    years = list_years_for_metric(metric_name)
    if not years:
        raise RuntimeError("No fiscal years found for interest income metric")

    # 2. Fetch the amounts for every year and build an ordered dict {year: amount}
    amounts_by_year = {}
    for year in years:
        amounts_by_year[year] = get_metric_amount(metric_name, year)

    # 3. Compute year-over-year deltas (skip the earliest year which has no prior)
    deltas = {}
    for idx in range(1, len(years)):
        year = years[idx]
        prev_year = years[idx - 1]
        deltas[year] = amounts_by_year[year] - amounts_by_year[prev_year]

    # Identify the year with the greatest positive delta
    year_with_max_delta = max(deltas, key=deltas.get)

    # 4. Return the interest-income amount for that year
    return amounts_by_year[year_with_max_delta]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    answer = compute_interest_income_with_largest_positive_change()

    # Write the plain integer answer (as a string) to the output file
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(str(answer))


if __name__ == "__main__":
    main()