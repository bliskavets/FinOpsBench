import argparse

# Import the tools that wrap database access -------------------------------
from tools import (
    get_operating_expense_change,
    calculate_percentage,
)


# ---------------------------------------------------------------------------
# This script reproduces the reasoning steps a competent analyst would take
# to answer the question:
#   "the 2011 to 2012 change in equipment and other rents is what percent of
#    the total expense increase in 2012?"
#
# Instead of hard-coding numbers, we call the public helper functions exposed
# in tools.py so that all required figures flow through the same interfaces an
# autonomous agent will later have to rely on.
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # Step-1: compute the dollar change (2012 minus 2011) for the target line.
    equip_change = get_operating_expense_change(
        category="equipment and other rents",
        base_year=2011,
        compare_year=2012,
    )

    # Step-2: compute the total operating expense change over the same period.
    total_change = get_operating_expense_change(
        category="total",
        base_year=2011,
        compare_year=2012,
    )

    # Step-3: express the first change as a percentage of the second.
    percent_val = calculate_percentage(part=equip_change, whole=total_change)

    # Step-4: format the result to one decimal place followed by the percent sign.
    answer_str = f"{percent_val:.1f}%"

    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
