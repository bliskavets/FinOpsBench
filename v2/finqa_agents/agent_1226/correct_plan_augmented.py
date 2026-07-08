import argparse

from tools_augmented import (
    list_companies,
    list_warranty_metric_names,
    get_metric_amount,
    calculate_percent_change,
    format_percentage,
)


def pick_masco_company() -> str:
    """Return the exact company name that contains the token "Masco".

    The DB could theoretically contain several similarly named companies. We
    match the *one* that includes the word "Masco" (case-insensitive)."""
    companies = list_companies()
    masco_like = [c for c in companies if "masco" in c.lower()]
    if not masco_like:
        raise RuntimeError("Could not locate Masco Corporation in company list.")
    # If duplicates existed we would pick the first – but only one is expected.
    return masco_like[0]


def select_accrual_metric(company_name: str) -> str:
    """Return the metric that corresponds to *accruals for warranties issued*.

    We inspect the available warranty-category metrics for *company_name* and
    pick the one whose name includes the distinctive substring
    "accruals_for_warranties_issued" (case insensitive).
    """
    metrics = list_warranty_metric_names(company_name)
    target = [m for m in metrics if "accruals_for_warranties_issued" in m.lower()]
    if not target:
        raise RuntimeError("Required warranty accrual metric not found.")
    return target[0]


def main():
    parser = argparse.ArgumentParser(
        description="Compute percent change in accruals for warranties issued (2011→2012) using augmented tools."
    )
    parser.add_argument("--output", required=True, help="File to write the final answer.")
    args = parser.parse_args()

    # STEP 1 – Identify correct company and metric via discovery helpers.
    company_name = pick_masco_company()
    metric_name = select_accrual_metric(company_name)

    # STEP 2 – Retrieve the monetary amounts for the two years of interest.
    amount_2012 = get_metric_amount(company_name, metric_name, 2012)
    amount_2011 = get_metric_amount(company_name, metric_name, 2011)

    # STEP 3 – Compute percent change and format nicely.
    pct_value = calculate_percent_change(amount_2012, amount_2011)
    answer = format_percentage(pct_value)

    # STEP 4 – Persist answer.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
