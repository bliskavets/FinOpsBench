import argparse

# Import the *augmented* toolset (built on top of the more complex DB schema)
from tools_augmented import (
    list_payment_categories,
    get_category_id,
    list_year_labels,
    get_year_id,
    get_amount,
    compute_percentage_decrease,
    format_percentage,
)


###############################################################################
# Constants that formalise the textual labels used throughout the plan
###############################################################################
CATEGORY_NAME = "deferred acquisition payments"
YEAR_FORMER_LABEL = "2011"
YEAR_LATER_LABEL = "2012"


###############################################################################
# Main plan – expressed entirely via the public tool API
###############################################################################

def main(output_path: str):
    """Follow a multi-hop plan to derive the requested percentage decrease.

    The steps performed are:
      1. Confirm the category exists (defensive) via `list_payment_categories`.
      2. Resolve its *category_id* using `get_category_id`.
      3. Enumerate available years (again defensive) via `list_year_labels`.
      4. Resolve both *year_id*s using `get_year_id` for 2011 and 2012.
      5. Retrieve the numeric *amount*s with `get_amount` for each (category_id, year_id).
      6. Compute the percentage decrease using `compute_percentage_decrease`.
      7. Format the numeric result into a percentage string via `format_percentage`.
      8. Persist the answer to the path supplied by the harness.
    """

    # 1. Affirm the category exists (not strictly required but showcases the tool)
    available_categories = list_payment_categories()
    if CATEGORY_NAME not in available_categories:
        raise RuntimeError(f"Expected category '{CATEGORY_NAME}' not found in DB.")

    # 2. Resolve category_id
    category_id = get_category_id(CATEGORY_NAME)

    # 3. & 4. Make sure both year labels are present and obtain their IDs
    available_years = list_year_labels()
    for y in (YEAR_FORMER_LABEL, YEAR_LATER_LABEL):
        if y not in available_years:
            raise RuntimeError(f"Year label '{y}' missing from DB.")

    former_year_id = get_year_id(YEAR_FORMER_LABEL)
    later_year_id = get_year_id(YEAR_LATER_LABEL)

    # 5. Fetch the actual cash amounts
    former_value = get_amount(category_id, former_year_id)  # value for 2011
    later_value = get_amount(category_id, later_year_id)    # value for 2012

    # 6. Compute the percentage decrease
    pct_decrease = compute_percentage_decrease(former_value, later_value)

    # 7. Turn it into a human-readable percentage string (two decimals)
    answer_str = format_percentage(pct_decrease, decimals=2)

    # 8. Write out the result so the evaluation harness can read it
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer_str)


###############################################################################
# Boilerplate CLI wrapper – kept minimal on purpose
###############################################################################

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the % decrease from 2011 to 2012 for deferred acquisition payments using the augmented DB & tools.")
    parser.add_argument("--output", required=True, help="Path to the output file for the answer.")
    args = parser.parse_args()

    main(args.output)
