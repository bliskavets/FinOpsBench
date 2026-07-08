import argparse
from pathlib import Path

# Import the tools that the agent will also have access to
from tools_augmented import (
    list_recurring_category_names,
    get_category_expenditure,
    sum_amounts,
    calculate_percentage_change,
)

def compute_total_recurring_capex(year: int) -> int:
    """Helper that aggregates the total recurring cap-ex for a given year."""
    categories = list_recurring_category_names()
    amounts = [get_category_expenditure(cat, year) for cat in categories]
    return sum_amounts(amounts)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the answer")
    args = parser.parse_args()

    # Step 1 – aggregate totals for 2006 and 2007 using the granular tables
    total_2006 = compute_total_recurring_capex(2006)
    total_2007 = compute_total_recurring_capex(2007)

    # Step 2 – compute the percent change
    percent_change = calculate_percentage_change(total_2006, total_2007)

    # Step 3 – persist the answer
    Path(args.output).write_text(percent_change)

if __name__ == "__main__":
    main()
