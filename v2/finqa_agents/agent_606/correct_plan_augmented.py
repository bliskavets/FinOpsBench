import argparse
from tools_augmented import (
    get_category_id_by_name,
    get_value_for_year_and_category,
    average_two_numbers,
)

def main():
    parser = argparse.ArgumentParser(description="Compute the required answer using augmented tools.")
    parser.add_argument("--output", required=True, help="File to write the final answer into")
    args = parser.parse_args()

    # Step-1: Resolve the internal identifier for the financial category of interest.
    cat_id = get_category_id_by_name("Noninterest Income")

    # Step-2: Retrieve the actual figures for the two target fiscal years.
    income_2008 = get_value_for_year_and_category(2008, cat_id)
    income_2009 = get_value_for_year_and_category(2009, cat_id)

    # Step-3: Compute their arithmetic mean via the dedicated helper tool.
    avg_income = average_two_numbers(income_2008, income_2009)  # (2.4 + 7.1) / 2 → 4.75

    # Step-4: Render as a compact string (strip trailing zeros) and persist.
    answer_str = ("%f" % avg_income).rstrip("0").rstrip(".")

    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
