import argparse
from tools_augmented import (
    find_company_id,
    find_account_id,
    get_year_end_balance,
    compute_cash_flow_effect,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to write the final answer"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Identify the company in the augmented DB
    # ------------------------------------------------------------------
    company_name = "Entergy Arkansas"
    company_id = find_company_id(company_name)
    if company_id is None:
        raise ValueError(f"Company '{company_name}' not found in database.")

    # ------------------------------------------------------------------
    # Step-2: Locate the specific working-capital account (Money Pool)
    # ------------------------------------------------------------------
    account_name = "Money Pool"
    account_id = find_account_id(company_id, account_name)
    if account_id is None:
        raise ValueError(
            f"Account '{account_name}' for company_id={company_id} not found."
        )

    # ------------------------------------------------------------------
    # Step-3: Pull the two successive year-end balances (2015 → 2016)
    # ------------------------------------------------------------------
    bal_2015 = get_year_end_balance(company_id, account_id, 2015)
    bal_2016 = get_year_end_balance(company_id, account_id, 2016)

    if bal_2015 is None or bal_2016 is None:
        raise ValueError("Year-end balances for 2015 or 2016 are missing.")

    # ------------------------------------------------------------------
    # Step-4: Translate the change in balance into a cash-flow impact
    # ------------------------------------------------------------------
    cash_flow_effect_thousands = compute_cash_flow_effect(bal_2015, bal_2016)

    # ------------------------------------------------------------------
    # Step-5: Persist the answer
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(cash_flow_effect_thousands))


if __name__ == "__main__":
    main()
