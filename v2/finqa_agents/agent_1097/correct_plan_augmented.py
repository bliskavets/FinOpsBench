import argparse
from tools_augmented import (
    resolve_metric_identifier,
    get_metric_canonical_name,
    list_years_for_metric,
    get_annual_metric_amount,
)


ALIAS_FOR_INTEREST_INCOME = "investment yield"  # An alias defined in the augmented DB


def compute_interest_income_largest_rise():
    """Return the interest-income figure (in millions) that exhibits the
    largest *year-over-year increase* over the three-year window 2006-2008.

    Tool path (multi-hop):
        1. resolve_metric_identifier  – translate the alias "investment yield"
           to the internal metric_id that corresponds to *interest income*.
        2. get_metric_canonical_name – (optional) fetch canonical name to make
           sure we indeed resolved to the expected metric.  This is an
           additional hop whose value is only to demonstrate chained usage.
        3. list_years_for_metric     – retrieve the fiscal years that carry a
           value for this metric.
        4. get_annual_metric_amount  – called once per year to gather the raw
           numbers that we will process locally.
        5. Plain Python              – compute the YOY deltas and pick the
           year that shows the biggest positive change; finally return that
           year’s original amount (the official answer *647*, for 2007).
    """

    # ------------------------------------------------------------------
    # 1. Resolve alias → metric_id
    # ------------------------------------------------------------------
    metric_id = resolve_metric_identifier(ALIAS_FOR_INTEREST_INCOME)
    if metric_id is None:
        raise RuntimeError(
            "Failed to resolve alias 'investment yield' to a metric identifier."
        )

    # ------------------------------------------------------------------
    # 2. (Optional validation) Retrieve the canonical name – this adds an extra
    #    tool hop and asserts we are indeed dealing with Interest Income.
    # ------------------------------------------------------------------
    canonical_name = get_metric_canonical_name(metric_id)
    if canonical_name.lower() != "interest income":
        raise RuntimeError(
            f"Resolved alias does not map to 'interest income' but to '{canonical_name}'."
        )

    # ------------------------------------------------------------------
    # 3. Obtain the list of fiscal years that hold data for this metric.
    # ------------------------------------------------------------------
    years = list_years_for_metric(metric_id)
    if not years:
        raise RuntimeError("No fiscal-year data found for interest income metric.")

    # ------------------------------------------------------------------
    # 4. Gather annual amounts for each of those years.
    # ------------------------------------------------------------------
    amounts_by_year = {
        yr: get_annual_metric_amount(metric_id, yr) for yr in years
    }

    # ------------------------------------------------------------------
    # 5. Compute year-over-year deltas and pick the biggest positive increase.
    # ------------------------------------------------------------------
    deltas = {}
    for idx in range(1, len(years)):
        yr = years[idx]
        prev = years[idx - 1]
        deltas[yr] = amounts_by_year[yr] - amounts_by_year[prev]

    # Identify the year with the largest positive delta
    target_year = max(deltas, key=deltas.get)

    # Return the original amount for that target year
    return amounts_by_year[target_year]


def main():
    parser = argparse.ArgumentParser(
        description="Compute the correct answer for the augmented environment."
    )
    parser.add_argument("--output", required=True, help="File to write the plain answer.")
    args = parser.parse_args()

    answer = compute_interest_income_largest_rise()

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(str(answer))


if __name__ == "__main__":
    main()