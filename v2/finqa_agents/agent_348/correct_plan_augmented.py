import argparse
from tools_augmented import (
    list_statement_ids,
    get_metric_id,
    get_metric_amount,
    calculate_absolute_percentage_change,
)

def fetch_net_revenue_for_year(year: int) -> float:
    """Helper that returns the *net revenue* figure for a specific year.

    Strategy:
    1. Obtain the internal metric_id for the human‐readable label "net_revenue".
    2. Retrieve all *income statement* IDs that belong to the given year.
    3. Take the first statement_id (the augmented DB generator always inserts
       exactly one per statement_type & year, but we stay generic).
    4. Look up the amount for the (statement_id, metric_id) pair.
    """
    metric_id = get_metric_id("net_revenue")

    statement_ids = list_statement_ids(year, statement_type="income")
    if not statement_ids:
        raise ValueError(f"No income statements found for year {year}.")

    # The design guarantees at least one; choose the first for determinism.
    stmt_id = statement_ids[0]

    amount = get_metric_amount(stmt_id, metric_id)
    return amount


def main():
    parser = argparse.ArgumentParser(description="Compute correct answer using augmented tools")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1: retrieve net revenue for 2010 and 2011 via multi-hop tool calls.
    revenue_2010 = fetch_net_revenue_for_year(2010)
    revenue_2011 = fetch_net_revenue_for_year(2011)

    # Step 2: compute absolute percentage change.
    percent_change = calculate_absolute_percentage_change(revenue_2010, revenue_2011)

    # Step 3: format as one decimal percentage string.
    answer = f"{percent_change:.1f}%"

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()