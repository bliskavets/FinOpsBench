import argparse

from tools_augmented import (
    get_company_id_by_name,
    get_account_id_by_name,
    get_quarterly_expense,
    compute_total_from_quarters,
    calculate_percentage_change,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute % change in SG&A rent expense from 2015 to 2016 using augmented toolset."
    )
    parser.add_argument(
        "--output", required=True, help="Path to a file where the final answer will be written."
    )
    args = parser.parse_args()

    # Step 1: Resolve primary keys for company and account.
    company_name = "Under Armour, Inc."
    account_name = "Rent Expense (SG&A)"
    company_id = get_company_id_by_name(company_name)
    account_id = get_account_id_by_name(account_name)

    # Step 2: Pull quarterly data for each year and aggregate to annual totals.
    quarters_2015 = get_quarterly_expense(company_id, account_id, 2015)
    quarters_2016 = get_quarterly_expense(company_id, account_id, 2016)

    total_2015 = compute_total_from_quarters(quarters_2015)
    total_2016 = compute_total_from_quarters(quarters_2016)

    # Step 3: Calculate the percentage change.
    answer = calculate_percentage_change(total_2015, total_2016)

    # Step 4: Persist answer so the evaluation script can read it.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()