import argparse
from tools_augmented import (
    find_companies_by_keyword,
    get_accounts_for_company,
    filter_accounts_by_type,
    get_balances_for_account,
    filter_payables,
    sum_amounts,
)


###############################################################################
# correct_plan_augmented.py                                                  #
#                                                                             #
# This script demonstrates – step-by-step – the exact chain of tool calls     #
# required to compute the answer to the question:                             #
#                                                                             #
#     "what was the sum of the entergy arkansas 2019s payables from 2015      #
#      to 2017 in millions"                                                   #
#                                                                             #
# All figures in the underlying database are expressed *in thousands*.  The   #
# expected answer (270111) is therefore the sum of the absolute values of the #
# payable balances (negative numbers) for the years 2015, 2016 and 2017.      #
###############################################################################


def compute_answer() -> int:
    """Run the multi-hop reasoning chain using the exposed tools."""

    # ---------------------------------------------------------------------
    # 1. Locate the company ID for "Entergy Arkansas".
    # ---------------------------------------------------------------------
    companies = find_companies_by_keyword("Entergy Arkansas")
    if not companies:
        raise RuntimeError("Target company not found in DB.")

    # There should be exactly one match; if multiple, take the first exact-name
    # match otherwise default to the first row.
    target_company_id = None
    for cid, name in companies:
        if name.lower() == "entergy arkansas":
            target_company_id = cid
            break
    if target_company_id is None:
        target_company_id = companies[0][0]

    # ---------------------------------------------------------------------
    # 2. Discover the company's accounts and isolate the money-pool account.
    # ---------------------------------------------------------------------
    all_accounts = get_accounts_for_company(target_company_id)
    money_pool_accounts = filter_accounts_by_type(all_accounts, "money_pool")
    if not money_pool_accounts:
        raise RuntimeError("Money-pool account not found for the company.")

    # There should be only one such account.
    money_pool_account_id = money_pool_accounts[0][0]

    # ---------------------------------------------------------------------
    # 3. Pull the raw yearly balances for the window 2015-2017.
    # ---------------------------------------------------------------------
    balances = get_balances_for_account(money_pool_account_id, 2015, 2017)

    # ---------------------------------------------------------------------
    # 4. Keep only payables (negative amounts) and convert to absolute values.
    # ---------------------------------------------------------------------
    payables_abs = filter_payables(balances)

    # ---------------------------------------------------------------------
    # 5. Sum the payables – the result is still expressed in *thousands*.
    # ---------------------------------------------------------------------
    total_thousands = sum_amounts(payables_abs)

    return total_thousands


def main():
    parser = argparse.ArgumentParser(description="Compute the correct answer via the augmented tool-chain.")
    parser.add_argument("--output", required=True, help="File where the plain-text answer will be written.")
    args = parser.parse_args()

    answer = compute_answer()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
