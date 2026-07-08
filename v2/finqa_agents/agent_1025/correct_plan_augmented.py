import argparse

# Import augmented tool layer
from tools_augmented import (
    get_line_item_id,
    get_cash_flow_statement_id,
    get_cash_flow_value,
    compute_percentage_change,
)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Derive the percentage change in UPS's net cash from operating activities "
            "between 2011 and 2012 using the augmented tooling layer."
        )
    )
    parser.add_argument(
        "--output", required=True, help="File path where the final answer will be written."
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 – Resolve the internal identifiers needed for look-ups.    
    # ------------------------------------------------------------------
    line_item_name = "Net cash from operating activities"
    line_item_id = get_line_item_id(line_item_name)

    stmt_2012 = get_cash_flow_statement_id("UPS", 2012)
    stmt_2011 = get_cash_flow_statement_id("UPS", 2011)

    # ------------------------------------------------------------------
    # Step 2 – Fetch the actual numeric figures (in millions).          
    # ------------------------------------------------------------------
    cash_2012 = get_cash_flow_value(stmt_2012, line_item_id)
    cash_2011 = get_cash_flow_value(stmt_2011, line_item_id)

    # ------------------------------------------------------------------
    # Step 3 – Compute the percentage change, rounded to whole percent. 
    # ------------------------------------------------------------------
    answer = compute_percentage_change(cash_2012, cash_2011)

    # ------------------------------------------------------------------
    # Step 4 – Persist answer for the evaluation harness.               
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

    # Also echo to STDOUT for manual debugging convenience.
    print(answer)


if __name__ == "__main__":
    main()
