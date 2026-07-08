import argparse
from datetime import datetime

from tools_augmented import (
    list_companies,
    get_statement_date,
    list_payment_categories,
    get_payment_amount,
    sum_numbers,
)

"""
correct_plan_augmented.py
=========================
Reference solution that makes use of the *augmented* toolset only.  The script
computes the cumulative long-term-debt maturities for the three-year horizon
that immediately follows the company’s most recent financial-statement date
(Dec 31 2016 in the synthetic dataset).  All amounts are already expressed in
thousands of US dollars – the requested reporting unit.

Reasoning path (mirrors what we expect from an agent):
-----------------------------------------------------
1. list_companies()           → discover every company in the database.
2. Select the company whose name contains the string "Entergy" – this is our
   target entity as implied by the narrative (“Entergy corporation…”).
3. get_statement_date()       → obtain the latest statement date for that
   company and convert it to a Python datetime.date object.  That date is
   2016-12-31.
4. Determine the start_year = statement_date.year + 1  → 2017.  Build the
   sequence [2017, 2018, 2019].
5. list_payment_categories()  → verify that "long_term_debt" exists (defensive
   coding, not strictly required but demonstrates potential agent action).
6. For each of the three years call get_payment_amount(company,
   "long_term_debt", year) to fetch individual figures.
7. sum_numbers([...])         → aggregate into the final total.
8. Persist the integer result to the path given via --output.
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="File that will receive the final answer"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: identify the correct company (contains the substring "Entergy")
    # ------------------------------------------------------------------
    companies = list_companies()
    entergy_candidates = [c for c in companies if "Entergy" in c]
    if not entergy_candidates:
        raise RuntimeError("No company with name containing 'Entergy' found.")

    # If several matches exist, pick the first alphabetically (deterministic)
    entergy_company = sorted(entergy_candidates)[0]

    # ------------------------------------------------------------------
    # Step 2: obtain the most recent statement date and compute the 3-year window
    # ------------------------------------------------------------------
    date_iso = get_statement_date(entergy_company)
    if not date_iso:
        raise RuntimeError(f"No statement date found for company {entergy_company}.")

    statement_year = datetime.strptime(date_iso, "%Y-%m-%d").year
    start_year = statement_year + 1
    target_years = [start_year, start_year + 1, start_year + 2]

    # ------------------------------------------------------------------
    # Step 3: ensure the relevant payment category exists
    # ------------------------------------------------------------------
    if "long_term_debt" not in list_payment_categories():
        raise RuntimeError("Category 'long_term_debt' not present in DB – invariant broken.")

    # ------------------------------------------------------------------
    # Step 4: fetch yearly amounts (default to 0 if missing)
    # ------------------------------------------------------------------
    yearly_amounts = [
        get_payment_amount(entergy_company, "long_term_debt", yr) for yr in target_years
    ]

    # ------------------------------------------------------------------
    # Step 5: aggregate and write answer
    # ------------------------------------------------------------------
    total_k = sum_numbers(yearly_amounts)

    with open(args.output, "w") as f_out:
        f_out.write(str(total_k))


if __name__ == "__main__":
    main()
