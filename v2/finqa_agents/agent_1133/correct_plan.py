import argparse
from pathlib import Path

# Import the helper tools we prepared for the synthetic environment
from tools import (
    list_real_estate_categories,
    get_amount_for_real_estate_category,
    get_total_real_estate_investments,
    format_percentage,
)


def main() -> str:
    """Derive the required percentage using only the public tools.

    Steps:
        1. Discover which categories are available (defensive programming).
        2. Fetch the numeric amount for the *operating rental properties* row.
        3. Fetch the *total real estate investments* figure via a specialised helper.
        4. Compute the percentage with one-decimal precision.
    """

    # 1. (Optional) Verify the category exists – this avoids silent failures if the
    #    DB content changes. We do not **need** the returned list later, but the
    #    check exemplifies a multi-hop plan that an agent could follow.
    categories = list_real_estate_categories()
    target_row = "operating rental properties"
    if target_row.lower() not in (c.lower() for c in categories):
        raise ValueError(f"Expected category '{target_row}' not present in DB.")

    # 2. Amount for the numerator
    operating_rental_amt = get_amount_for_real_estate_category(target_row)

    # 3. Amount for the denominator (total investments)
    total_investments_amt = get_total_real_estate_investments()

    # 4. Compute the percentage (one decimal place)
    answer = format_percentage(operating_rental_amt, total_investments_amt, decimal_places=1)
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the required percentage for the Duke Realty task.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()

    result = main()

    output_path = Path(args.output)
    output_path.write_text(result, encoding="utf-8")
