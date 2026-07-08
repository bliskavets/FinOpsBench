import argparse

from tools_augmented import (
    get_company_id_by_name,
    get_cash_flow_statement_id,
    get_cash_flow_item_amount_millions,
    calculate_percentage_change,
    format_percentage_rounded,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage increase in Intel's net cash provided by operating activities from 2012 to 2013 using the augmented toolset.")
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    # Step 1: Resolve Intel's internal company identifier.
    intel_id = get_company_id_by_name("Intel")

    # Step 2: Fetch the cash-flow statement identifiers for the two fiscal years.
    stmt_2013_id = get_cash_flow_statement_id(intel_id, 2013)
    stmt_2012_id = get_cash_flow_statement_id(intel_id, 2012)

    # Step 3: Extract the operating activities cash-flow amounts (in millions).
    op_cf_2013 = get_cash_flow_item_amount_millions(stmt_2013_id, "operating_activities")
    op_cf_2012 = get_cash_flow_item_amount_millions(stmt_2012_id, "operating_activities")

    # Step 4: Calculate the percentage change.
    pct_change = calculate_percentage_change(op_cf_2013, op_cf_2012)

    # Step 5: Format the result as an integer percentage string.
    answer = format_percentage_rounded(pct_change)

    # Step 6: Persist the answer.
    with open(args.output, "w") as f:
        f.write(answer)

    return answer


if __name__ == "__main__":
    main()