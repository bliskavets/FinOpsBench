import argparse
from tools_augmented import (
    list_sections,
    get_categories_in_section,
    get_amount_for_category_year,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # --- Hop 1: discover the appropriate financial section -----------------
    target_section = None
    for section in list_sections():
        # The wording in the scenario implies the data lives under something like
        # "Other Income & Expense". Perform a case-insensitive check to find it.
        if "other income" in section.lower():
            target_section = section
            break

    if target_section is None:
        raise RuntimeError("Could not locate the relevant financial section")

    # --- Hop 2: enumerate categories within that section -------------------
    categories = get_categories_in_section(target_section)

    # We expect to find at least these two categories
    cat_interest = None
    cat_total_other = None
    for cat in categories:
        low = cat.lower()
        if "interest and dividend" in low:
            cat_interest = cat
        elif "total other income" in low:
            cat_total_other = cat

    if cat_interest is None or cat_total_other is None:
        raise RuntimeError("Needed categories not found in section")

    # --- Hop 3: fetch the numeric amounts for 2011 -------------------------
    year = 2011
    interest_amount = get_amount_for_category_year(cat_interest, year)
    total_other_amount = get_amount_for_category_year(cat_total_other, year)

    if interest_amount is None or total_other_amount is None:
        raise RuntimeError("Amounts not found for the requested year")

    # --- Hop 4: compute the percentage ------------------------------------
    percent_value = calculate_percentage(interest_amount, total_other_amount, decimals=2)

    # Round to nearest whole number, as per reference answer format
    final_answer = str(int(round(percent_value)))

    # --- Output -----------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(final_answer)


if __name__ == "__main__":
    main()
