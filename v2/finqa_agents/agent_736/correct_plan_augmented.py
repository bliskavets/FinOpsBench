import argparse
from tools_augmented import (
    get_financial_statement_id,
    get_balance_sheet_items,
    get_glossary_definition,
)


def _get_item_amount(items_map, exact_name):
    """Case-insensitive lookup of *exact_name* inside *items_map* keys."""
    for k, v in items_map.items():
        if k.lower() == exact_name.lower():
            return v
    raise KeyError(f"'{exact_name}' not found in items: {list(items_map)}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    year = 2008

    # 1) Retrieve textbook definition (for transparency of reasoning)
    _ = get_glossary_definition("Working Capital")  # not strictly needed but part of the plan

    # 2) Locate the relevant balance-sheet statement
    stmt_id = get_financial_statement_id(year, "Balance Sheet")
    if stmt_id == -1:
        raise RuntimeError(f"No balance-sheet statement found for {year}.")

    # 3) Pull every line item belonging to that statement
    items_map = get_balance_sheet_items(stmt_id)

    # 4) Extract the specific components demanded by the definition
    current_assets = _get_item_amount(items_map, "Current Assets")
    current_liabilities = _get_item_amount(items_map, "Current Liabilities")

    # 5) Compute working capital
    working_capital = current_assets - current_liabilities  # 164 – 62 = 102

    # 6) Persist the answer in the expected format
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(f"$ {working_capital}")


if __name__ == "__main__":
    main()
