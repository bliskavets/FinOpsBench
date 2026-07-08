import argparse

from tools_augmented import (
    find_company_id,
    get_balance_sheet_statement_id,
    get_statement_metric_value,
    calculate_equity,
)


# ---------------------------------------------------------------------------
# Correct plan (augmented environment)
# ---------------------------------------------------------------------------
# Steps to derive the pro-forma shareholders’ equity for JPMorgan Chase in 2007
#   1. Resolve the company’s internal identifier using its canonical name.
#   2. Locate the 2007 balance-sheet statement for that company.
#   3. Pull the pro-forma Assets value from that statement.
#   4. Pull the pro-forma Liabilities value from that statement.
#   5. Compute equity = Assets – Liabilities.
#   6. Round to nearest integer (billions) and emit as string.
# The implementation below follows the exact sequence above, utilising only the
# public tools exposed in tools_augmented.py.
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Step 1 – company lookup
    company_name = "JPMorgan Chase & Co."
    company_id = find_company_id(company_name)

    # Step 2 – obtain the 2007 balance-sheet statement id
    statement_id = get_balance_sheet_statement_id(company_id, 2007)

    # Step 3 – fetch pro-forma Assets value
    assets_pf = get_statement_metric_value(statement_id, "assets", basis="pro_forma")

    # Step 4 – fetch pro-forma Liabilities value
    liabilities_pf = get_statement_metric_value(
        statement_id, "liabilities", basis="pro_forma"
    )

    # Step 5 – compute shareholders’ equity
    equity_pf = calculate_equity(assets_pf, liabilities_pf)

    # Step 6 – format result as per task requirements (integer, billions)
    answer = str(int(round(equity_pf)))

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
