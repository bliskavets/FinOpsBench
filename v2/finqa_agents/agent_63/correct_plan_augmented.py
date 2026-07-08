import argparse

# Import ONLY the high-level tools that the agent itself would be able to call
from tools_augmented import (
    get_expenses_by_category_year,
    aggregate_amounts,
    compute_percent_change,
)

CATEGORY = "information technology integration"


def solve_percent_change() -> str:
    """Follow a *multi-hop* chain of tool calls to derive the answer.

    1. Pull *per-business-unit* expense rows for 2006 and 2007 via
       `get_expenses_by_category_year` (tool #1)
    2. Aggregate the individual BU amounts with `aggregate_amounts` (tool #2)
    3. Feed the two yearly totals into `compute_percent_change` (tool #3)
    4. Format the numeric result as a percentage string with one decimal
       place, matching the ground-truth answer format.
    """
    # --- Year-specific aggregation -----------------------------------------
    expenses_2006 = [amt for _unit, amt in get_expenses_by_category_year(CATEGORY, 2006)]
    total_2006 = aggregate_amounts(expenses_2006)

    expenses_2007 = [amt for _unit, amt in get_expenses_by_category_year(CATEGORY, 2007)]
    total_2007 = aggregate_amounts(expenses_2007)

    # --- Compute the percent change ---------------------------------------
    pct_change = compute_percent_change(total_2006, total_2007)

    # Round to one decimal place as in the expected answer
    return f"{round(pct_change, 1)}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    answer = solve_percent_change()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()