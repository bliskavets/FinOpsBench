import argparse
from pathlib import Path

# Import the public tools produced in ``tools.py``
from tools import (
    list_available_financial_years,
    get_net_revenue,
    calculate_percent_change_relative_to_later_year,
)

def derive_relevant_years() -> tuple[int, int]:
    """Identify the two consecutive years that appear in the synthetic DB.

    The current problem statement implicitly targets 2016 → 2017, but we
    purpose-discover them so the logic keeps working should the database be
    regenerated with different—but still *two*—years of data.
    """
    years = list_available_financial_years()
    if len(years) < 2:
        raise ValueError("Expected at least two financial years in the database.")

    # The task description refers to an *earlier* and a *later* year.  Assuming
    # years are returned in ascending order, pick the last two.
    earlier_year, later_year = years[-2], years[-1]
    return earlier_year, later_year

def generate_answer() -> str:
    """Compute the percent change in net revenue and return it as a string."""
    # STEP 1: determine the years we should compare
    earlier_year, later_year = derive_relevant_years()

    # STEP 2: fetch the metric for each year (one tool call per year)
    revenue_earlier = get_net_revenue(earlier_year)
    revenue_later = get_net_revenue(later_year)

    # STEP 3: compute the percentage change using the dedicated helper tool
    pct_change = calculate_percent_change_relative_to_later_year(revenue_earlier, revenue_later)

    # Format with two decimal places and a percent sign to match expected output
    return f"{pct_change:.2f}%"

def main():
    parser = argparse.ArgumentParser(description="Derive the percent change in net revenue between two years.")
    parser.add_argument("--output", required=True, help="File path where the answer string should be written.")
    args = parser.parse_args()

    answer = generate_answer()

    # Persist the result exactly as the grading script expects
    Path(args.output).write_text(answer, encoding="utf-8")

if __name__ == "__main__":
    main()
