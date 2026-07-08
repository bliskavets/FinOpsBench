import argparse

from tools import (
    get_long_term_debt_amount,
    calculate_percent_change,
    format_percentage,
)

# ---------------------------------------------------------------------------
# correct_plan.py
# ---------------------------------------------------------------------------
# This script demonstrates the "gold" reasoning chain an agent is expected to
# discover by using the available tools.
# Steps to solve the task programmatically:
#   1. Retrieve Citigroup Parent Company long-term-debt maturities for 2010.
#   2. Retrieve the same value for 2011.
#   3. Compute the percentage change between 2010 and 2011.
#   4. Format the numeric result as a percentage string with one decimal place.
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write final answer")
    args = parser.parse_args()

    entity = "Citigroup Parent Company"

    # Step 1 & 2: obtain raw figures (in millions of USD) via provided tool.
    value_2010 = get_long_term_debt_amount(entity, 2010)
    value_2011 = get_long_term_debt_amount(entity, 2011)

    # Step 3: calculate percentage change.
    percent_change = calculate_percent_change(value_2010, value_2011)

    # Step 4: human-friendly formatting (e.g., "13.3%").
    answer = format_percentage(percent_change)

    # Persist answer for the evaluation harness.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
