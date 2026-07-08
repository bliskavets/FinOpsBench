import argparse
from tools_augmented import (
    get_year_id,
    get_category_id,
    get_rental_amount_thousands,
    convert_thousands_to_dollars,
    add_numbers,
)


def main():
    parser = argparse.ArgumentParser(
        description="Derive the correct answer for the finance question using the AUGMENTED tool-set."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the output file where the answer will be stored."
    )
    args = parser.parse_args()

    # Step 1: Resolve identifiers needed for the DB lookup.
    year_id_2011 = get_year_id(2011)
    year_id_2010 = get_year_id(2010)
    category_id_pct_rent = get_category_id("percentage_rent_on_sales")

    # Step 2: Fetch the rental amounts (in thousands of dollars).
    rent_2011_thousands = get_rental_amount_thousands(year_id_2011, category_id_pct_rent)
    rent_2010_thousands = get_rental_amount_thousands(year_id_2010, category_id_pct_rent)

    # Step 3: Convert the figures from thousands to full dollars.
    rent_2011_dollars = convert_thousands_to_dollars(rent_2011_thousands)
    rent_2010_dollars = convert_thousands_to_dollars(rent_2010_thousands)

    # Step 4: Sum the two amounts.
    total_dollars = add_numbers(rent_2011_dollars, rent_2010_dollars)

    # Step 5: Persist answer.
    with open(args.output, "w") as f:
        f.write(str(total_dollars))


if __name__ == "__main__":
    main()
