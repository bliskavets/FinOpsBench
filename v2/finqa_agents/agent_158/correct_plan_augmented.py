import argparse
from tools_augmented import (
    find_entity_id,
    get_financial_statement_id,
    get_line_item_amount_million,
    compute_debt_to_asset_ratio,
)

AS_OF_DATE = "2008-12-31"
ENTITIES = ["Juniperus", "JCHL"]


def main():
    parser = argparse.ArgumentParser(
        description="Compute combined debt-to-asset ratio for Juniperus & JCHL using augmented tools"
    )
    parser.add_argument("--output", required=True, help="File to write the final numeric answer")
    args = parser.parse_args()

    total_assets = 0.0
    total_liabilities = 0.0

    for legal_name in ENTITIES:
        # --- hop 1: resolve entity id ---
        entity_id = find_entity_id(legal_name)

        # --- hop 2: locate exact statement header for the reporting date ---
        statement_id = get_financial_statement_id(entity_id, AS_OF_DATE)

        # --- hop 3: fetch numeric line-items within that statement ---
        assets = get_line_item_amount_million(statement_id, "Total Assets")
        liabilities = get_line_item_amount_million(statement_id, "Total Liabilities")

        total_assets += assets
        total_liabilities += liabilities

    # --- hop 4: compute final metric ---
    ratio = compute_debt_to_asset_ratio(total_liabilities, total_assets, precision=2)

    with open(args.output, "w") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    main()
