import argparse
from typing import Optional

# Import the public tools that the agent will later use.  Our deterministic
# "correct plan" must restrict itself to exactly the same API surface.
from tools import (
    list_facilities_with_loc_cap,
    get_letter_credit_capacity,
    get_outstanding_letters_of_credit,
    calculate_percentage_available,
)

REPORT_DATE = "2007-12-31"  # ISO date we care about (December 31, 2007)


def pick_relevant_facility() -> str:
    """In the minimal synthetic DB there is exactly one facility that has
    LOC capability.  Still, we keep this helper to make the plan robust
    against future extensions where multiple candidates might exist.
    Our heuristic is to select the first facility returned by the list
    function.  (In an augmented DB we could add smarter filtering.)
    """
    facilities = list_facilities_with_loc_cap()
    if not facilities:
        raise RuntimeError("No facilities with LOC capability found in DB")
    # The list is deterministic because the DB generator inserts rows in a
    # fixed order; hence taking the first element is stable.
    return facilities[0]


def main() -> str:
    # 1. Identify which credit facility is relevant.
    facility_name = pick_relevant_facility()

    # 2. Retrieve numerical inputs from the tools layer.
    total_capacity = get_letter_credit_capacity(facility_name)  # in millions USD
    outstanding_loc = get_outstanding_letters_of_credit(facility_name, REPORT_DATE)

    # 3. Compute the desired metric.
    pct_available = calculate_percentage_available(total_capacity, outstanding_loc)

    # 4. Format with a single decimal place followed by a percent sign so that
    # it exactly matches the expected representation, e.g., "86.7%".
    answer = f"{pct_available:.1f}%"
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the reference (ground-truth) solution.")
    parser.add_argument("--output", required=True, help="Path to write the answer string to.")
    args = parser.parse_args()

    result = main()
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(result)
