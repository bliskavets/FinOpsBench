import argparse
from tools_augmented import (
    get_available_debt_classifications,
    list_issue_ids_by_classification,
    list_maturities_between_years,
)

START_YEAR_EXCLUSIVE = 2008  # we want years strictly after 2008
END_YEAR_INCLUSIVE = 2013   # five-year window 2009-2013
TARGET_CLASSIFICATION = "long_term"


def compute_five_year_long_term_sum() -> int:
    """Return the total amount (in thousands) of *long-term* debt maturities
    scheduled in the first five calendar years after 2008 (i.e. 2009-2013).
    The function composes several helper tools, mirroring the hops an agent
    would have to perform:

    1. Discover which debt classifications exist.
    2. Pick the "long_term" classification from that list.
    3. Enumerate every issue_id that belongs to the chosen classification.
    4. For each such issue, pull its maturities inside the 2009-2013 window.
    5. Aggregate the amounts.
    """
    # 1) Discover available classifications and verify our target exists.
    classifications = get_available_debt_classifications()
    if TARGET_CLASSIFICATION not in classifications:
        raise RuntimeError(
            f"Classification '{TARGET_CLASSIFICATION}' not present; found {classifications}"
        )

    # 2) Fetch all issue_ids tagged as long-term.
    issue_ids = list_issue_ids_by_classification(TARGET_CLASSIFICATION)

    total = 0
    # 3) For each long-term issue, gather maturities within the 5-year window.
    for iid in issue_ids:
        maturities = list_maturities_between_years(
            iid, START_YEAR_EXCLUSIVE + 1, END_YEAR_INCLUSIVE
        )  # years 2009-2013 inclusive
        # 4) Accumulate the amounts.
        for _year, amt in maturities:
            total += amt
    return total


def main():
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented) to answer the long-term debt question."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    answer_int = compute_five_year_long_term_sum()

    with open(args.output, "w") as f:
        f.write(str(answer_int))


if __name__ == "__main__":
    main()
