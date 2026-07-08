import argparse
from tools_augmented import (
    list_all_obligation_categories,
    get_obligation_category_id,
    get_category_total_for_year,
    get_component_amount,
    calculate_percentage,
)

def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage share of pension & post-retirement liabilities that are included in Intel's total 'other long-term liabilities' as of December 28, 2013 (fiscal year 2013)."
    )
    parser.add_argument("--output", required=True, help="Destination file for the answer string.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Hop 0 (optional): discover which obligation categories exist.
    # This mirrors what an LLM agent might do first.  The resulting list
    # is not directly used later, but the call demonstrates how an agent
    # could explore the database.
    # ------------------------------------------------------------------
    _available_categories = list_all_obligation_categories()

    # ------------------------------------------------------------------
    # Hop 1: convert the human-readable category name to its internal ID.
    # ------------------------------------------------------------------
    category_name = "other long-term liabilities"
    category_id = get_obligation_category_id(category_name)

    # ------------------------------------------------------------------
    # Hop 2: fetch the total amount for that category (denominator).
    # ------------------------------------------------------------------
    fiscal_year = 2013
    total_liabilities_mil = get_category_total_for_year(category_id, fiscal_year)

    # ------------------------------------------------------------------
    # Hop 3: obtain the component that corresponds to pension &
    #        post-retirement benefit plans (numerator).
    # ------------------------------------------------------------------
    pension_component_mil = get_component_amount(category_id, fiscal_year, "pension")

    # ------------------------------------------------------------------
    # Hop 4: calculate the percentage.
    # ------------------------------------------------------------------
    answer = calculate_percentage(pension_component_mil, total_liabilities_mil, precision=1)

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
