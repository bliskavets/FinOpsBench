import argparse
from tools_augmented import (
    list_years_with_repurchase,
    list_quarters_for_year,
    list_months_in_quarter,
    get_monthly_repurchase_data,
)

"""
correct_plan_augmented.py
─────────────────────────
Solves the query:
    "what is the total cash used for the repurchase of shares during the last
     three months of the year , ( in millions ) ?"

We are operating on the *augmented* version of the synthetic database and may
only interact with it through the functions exposed in tools_augmented.py.

Reasoning path implemented here (all steps rely exclusively on tools):

1. Determine the latest year that contains share-repurchase information.
2. For that year, determine the latest quarter that has any repurchase data –
   that is necessarily Q4 (the last three months of the year), but we discover
   it algorithmically via the tools.
3. Obtain the list of database month_id values that belong to that (year, Q4).
4. For each month_id, retrieve the number of shares repurchased and the average
   price paid per share.
5. Compute the cash spent per month (shares × price) and aggregate across the
   three months.
6. Convert the result from dollars to *millions* of dollars and round to one
   decimal place, matching the formatting convention in the accompanying SEC
   filing.
7. Write the answer as a string to the path supplied via --output.
"""


def compute_cash_used_last_quarter_millions() -> float:
    # 1. Latest year with data
    years = list_years_with_repurchase()
    if not years:
        raise RuntimeError("No share-repurchase data found in the database.")
    latest_year = max(years)

    # 2. Latest quarter within that year (should be 4, but derive programmatically)
    quarters = list_quarters_for_year(latest_year)
    if not quarters:
        raise RuntimeError(f"No quarters found for year {latest_year}.")
    last_quarter = max(quarters)

    # 3. Month IDs for that quarter
    month_ids = list_months_in_quarter(latest_year, last_quarter)
    if not month_ids:
        raise RuntimeError(
            f"Quarter {last_quarter} of year {latest_year} contains no months in DB."
        )

    # 4-5. Aggregate cash outflow
    total_cash_dollars = 0.0
    for m_id in month_ids:
        data = get_monthly_repurchase_data(m_id)  # {'shares': int, 'average_price': float}
        total_cash_dollars += data["shares"] * data["average_price"]

    # 6. Convert to millions and round to one decimal place
    return round(total_cash_dollars / 1_000_000, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    answer_val = compute_cash_used_last_quarter_millions()
    answer_str = f"{answer_val}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
