import argparse
from typing import List, Optional

# Import the public tools that the agent will also receive
from tools import (
    list_years_for_category,
    get_debt_securities_and_loans_amount,
    get_max_value,
)


def compute_largest_debt_s_and_l() -> Optional[int]:
    """Implements the multi-hop reasoning chain required to answer the
    question:

        "in millions for 2015 , 2014 , and 2013 , what were the largest amount
        of debt securities and loans?"

    Hop-by-hop plan:
        1. Discover which years have data for the category.
        2. For each of those years pull the numeric amount.
        3. Compute the maximum of the collected amounts.
    """
    # Step 1 – obtain the list of years we have information for.  We rely on the
    # helper tool so that the caller does not need to hard-code the years.
    years: List[int] = list_years_for_category("debt securities and loans")

    # Although the question only mentions 2013-2015, we trust the database to
    # return precisely those years; if extra years were present, the logic
    # would still work (only the maximum is needed).

    # Step 2 – gather the figures for each year using the dedicated accessor.
    amounts: List[int] = []
    for yr in years:
        amt = get_debt_securities_and_loans_amount(yr)
        if amt is not None:
            amounts.append(amt)

    # Step 3 – compute the maximum value.
    largest_value: Optional[int] = get_max_value(amounts)
    return largest_value



def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    answer = compute_largest_debt_s_and_l()

    # Write the final answer as a simple scalar string.
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(str(answer))


if __name__ == "__main__":
    main()
