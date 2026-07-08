import argparse

from tools_augmented import (
    get_event_id_by_name,
    get_category_id,
    get_adjustment_amount_for_event,
    absolute_value,
    calculate_percentage,
)


def compute_tax_rate() -> str:
    """Follow the indirections introduced in the *augmented* DB to recover the
    tax-rate that applies to the gross cumulative-effect adjustment recognised
    on adoption of the OTTI guidance.

    Logical recipe (multi-hop):
    1. Locate the event ID for the human-readable accounting event name.
    2. Translate the category labels ("gross", "tax") into their internal IDs.
    3. Fetch the USD-denominated adjustment amounts for those (event, category)
       pairs.
    4. Convert the tax amount to its absolute magnitude because it is stored as
       a negative number (parentheses in the disclosure).
    5. Express the tax as a percentage of the gross – rounded to one decimal
       place – which yields the requested tax rate.
    """

    # 1. Resolve indirections -------------------------------------------------
    event_id = get_event_id_by_name("OTTI Guidance Adoption")
    if event_id is None:
        raise RuntimeError("Critical event not found in database – cannot proceed.")

    gross_cat_id = get_category_id("gross")
    tax_cat_id = get_category_id("tax")
    if gross_cat_id is None or tax_cat_id is None:
        raise RuntimeError("Required adjustment categories missing from DB.")

    # 2. Retrieve numeric values ---------------------------------------------
    gross_amount = get_adjustment_amount_for_event(event_id, gross_cat_id, currency="USD")
    tax_amount = get_adjustment_amount_for_event(event_id, tax_cat_id, currency="USD")

    # 3. Compute percentage ---------------------------------------------------
    tax_positive = absolute_value(tax_amount)
    tax_rate = calculate_percentage(tax_positive, gross_amount, rounding=1)
    return tax_rate


def main():
    parser = argparse.ArgumentParser(description="Derive the tax rate on the gross cumulative-effect adjustment.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written")
    args = parser.parse_args()

    answer = compute_tax_rate()

    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()