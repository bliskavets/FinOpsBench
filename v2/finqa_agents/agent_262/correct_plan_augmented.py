import argparse

from tools_augmented import (
    get_account_id,
    get_balance_usd_mn,
    get_category_id,
    get_income_amount,
    compute_simple_return,
    format_percentage,
)


def derive_average_return_2013() -> str:
    """Follow a multi-hop path through the augmented tool set to compute the
    average return earned on the company’s cash & equivalents for 2013.

    Logical steps (matching the intended tool hops):
        1. Resolve the textual account name ("Investment Portfolio") to its
           numeric account_id.
        2. Fetch the 31-Dec-2013 balance for that account.
        3. Resolve the textual income category name ("InterestIncome") to its
           numeric category_id.
        4. Fetch the income amount for that account/category/year triple.
        5. Compute the simple return (income ÷ balance) in percent form.
        6. Format the percentage with one decimal place and a trailing "%".
    """

    # 1. Account lookup -----------------------------------------------------
    account_name = "Investment Portfolio"
    acct_id = get_account_id(account_name)
    if acct_id is None:
        raise ValueError(f"Account '{account_name}' not found in database.")

    # 2. Year-end balance ---------------------------------------------------
    year = 2013
    balance_mn = get_balance_usd_mn(acct_id, year)
    if balance_mn is None:
        raise ValueError(f"No balance stored for account {acct_id} in {year}.")

    # 3. Income category lookup --------------------------------------------
    category_name = "InterestIncome"
    cat_id = get_category_id(category_name)
    if cat_id is None:
        raise ValueError(f"Income category '{category_name}' not found.")

    # 4. Interest income amount --------------------------------------------
    income_mn = get_income_amount(acct_id, cat_id, year)
    if income_mn is None:
        raise ValueError(
            f"No income data for acct={acct_id}, cat={cat_id}, year={year}."
        )

    # 5. Compute annual return (percentage) --------------------------------
    return_pct = compute_simple_return(income_mn, balance_mn, as_percentage=True)

    # 6. Human-friendly formatting -----------------------------------------
    formatted_answer = format_percentage(return_pct, decimals=1)  # "1.5%"

    return formatted_answer


def main():
    parser = argparse.ArgumentParser(
        description="Derive the average return on 2013 cash investments using augmented tools."
    )
    parser.add_argument(
        "--output", required=True, help="File path where the answer string will be written."
    )
    args = parser.parse_args()

    answer = derive_average_return_2013()

    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
