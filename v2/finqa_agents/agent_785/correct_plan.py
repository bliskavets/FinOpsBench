import argparse

from tools import (
    list_fiscal_years_for_company,
    get_value_for_company_year,
)

# ---------------------------------------------------------------------------
# correct_plan.py
# ---------------------------------------------------------------------------
# This script shows, step-by-step, one viable solution path that an autonomous
# agent could discover by composing the public tools exposed in tools.py.
#
# The goal is to answer the question:
#   "what was the cumulative change in value for apple inc . between 2008 and 2013?"
#
# The logic purposely does NOT assume that 2008 and 2013 are hard-coded in the
# database.  Instead, it queries which fiscal years exist for Apple Inc. and
# then pulls the first and last years from that set.  This makes the plan more
# general and demonstrates meaningful tool usage.
# ---------------------------------------------------------------------------

def compute_cumulative_change(company: str) -> int:
    """Compute Δ = value(last_year) – value(first_year) for the supplied company."""
    # 1) Discover what fiscal-year records exist for the company.
    years = list_fiscal_years_for_company(company)
    if not years:
        raise ValueError(f"No fiscal-year data found for company '{company}'.")

    first_year, last_year = years[0], years[-1]

    # 2) Pull the shareholder-return values for those two anchor years.
    first_val = get_value_for_company_year(company, first_year)
    last_val = get_value_for_company_year(company, last_year)

    # 3) Calculate the cumulative change between the two endpoints.
    return last_val - first_val


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        required=True,
        help="File path where the answer will be written as plain text.",
    )
    args = parser.parse_args()

    answer = compute_cumulative_change("Apple Inc.")

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
