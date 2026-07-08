import argparse
from tools import (
    list_rd_expense_years,
    get_rd_expense,
    calculate_percentage_change,
    format_percentage,
)

"""correct_plan.py
This script represents the *gold* reasoning chain that an agent is ultimately
supposed to discover by using the available tools.
The steps are deliberately explicit so that they can be mirrored by an LLM that
has access only to the same high-level tools (and **not** to the raw database).

High-level algorithm
--------------------
1. Discover which fiscal years have R&D data              -> list_rd_expense_years()
2. Retrieve the 2015 R&D expense                          -> get_rd_expense(2015)
3. Retrieve the 2016 R&D expense                          -> get_rd_expense(2016)
4. Compute the % change from 2015 to 2016                 -> calculate_percentage_change()
5. Nicely format the percentage with one decimal place    -> format_percentage()
6. Persist the final answer to the requested --output path.
"""


def main():
    parser = argparse.ArgumentParser(
        description="Compute percentage change in R&D expenses from 2015 to 2016 using provided tools."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written."
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Verify the needed years exist (defensive programming, showcases
    #    usage of an extra tool so that the agent has to reason in >1 hop)
    # ------------------------------------------------------------------
    years_available = list_rd_expense_years()
    if 2015 not in years_available or 2016 not in years_available:
        raise ValueError("Required fiscal years 2015 and 2016 are not present in the data set.")

    # ------------------------------------------------------------------
    # 2. & 3. Fetch the raw amounts (in millions USD)
    # ------------------------------------------------------------------
    expense_2015 = get_rd_expense(2015)
    expense_2016 = get_rd_expense(2016)

    # ------------------------------------------------------------------
    # 4. Compute percentage change (2016 vs 2015)
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(expense_2015, expense_2016)

    # ------------------------------------------------------------------
    # 5. Pretty-print (one decimal place, trailing % sign)
    # ------------------------------------------------------------------
    answer_string = format_percentage(pct_change, decimals=1)

    # ------------------------------------------------------------------
    # 6. Persist
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_string)


if __name__ == "__main__":
    main()
