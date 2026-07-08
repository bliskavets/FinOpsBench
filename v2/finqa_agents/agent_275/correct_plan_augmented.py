import argparse
from tools_augmented import (
    list_investment_categories,
    get_first_and_last_dates_for_year,
    get_balance_on_date,
    compute_percentage_change,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # 1. Decide which investment bucket we are interested in
    target_category = "level 3"
    target_year = 2018

    # 2. Sanity-check that the category exists so we fail fast if DB is wrong
    if target_category.lower() not in [c.lower() for c in list_investment_categories()]:
        raise ValueError(f"Category '{target_category}' not present in database")

    # 3. Discover the first and last snapshot dates that fall inside the year
    start_date, end_date = get_first_and_last_dates_for_year(target_category, target_year)

    # 4. Retrieve the corresponding balances
    start_balance = get_balance_on_date(target_category, start_date)
    end_balance = get_balance_on_date(target_category, end_date)

    # 5. Compute the % change (negative ==> decrease)
    pct_change = compute_percentage_change(start_balance, end_balance)

    # 6. Format answer with a single decimal place, matching expected style
    answer = f"{pct_change:.1f}%" if pct_change % 1 else f"{int(pct_change)}%"

    # 7. Persist answer for the evaluation harness
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
