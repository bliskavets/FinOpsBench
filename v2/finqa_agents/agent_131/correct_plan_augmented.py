import argparse
from tools_augmented import (
    get_cash_flow_statement_id,
    list_financing_line_items,
    calculate_percentage_change,
)

TARGET_LINE_ITEM = "net_cash_used_in_financing_activities"


def fetch_line_item_amount(year: int) -> float:
    """Utility that retrieves the amount for our *target* financing line item
    for a given fiscal year.  Internally performs two hops:
    1. Obtain the cash-flow statement id for the year.
    2. Enumerate all financing line-items for that statement and extract the
       required one.
    This mirrors the intended multi-step reasoning path for an agent.
    """
    statement_id = get_cash_flow_statement_id(year)
    line_items = list_financing_line_items(statement_id)

    for name, amount in line_items:
        if name == TARGET_LINE_ITEM:
            return amount

    # If we reach here, the required line-item is missing, which should not
    # happen in the curated synthetic DB.
    raise ValueError(f"Line item '{TARGET_LINE_ITEM}' not found for year {year}.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="File where the final answer will be written"
    )
    args = parser.parse_args()

    # ---------------------------------------------------------------
    # Step 1 – gather raw numbers for 2006 and 2007 (two-hop each)
    # ---------------------------------------------------------------
    amount_2006 = fetch_line_item_amount(2006)
    amount_2007 = fetch_line_item_amount(2007)

    # ---------------------------------------------------------------
    # Step 2 – compute percentage change using the provided helper
    # ---------------------------------------------------------------
    pct_change = calculate_percentage_change(amount_2006, amount_2007)

    # ---------------------------------------------------------------
    # Step 3 – format as one decimal place followed by "%"
    # ---------------------------------------------------------------
    answer = f"{pct_change:.1f}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
