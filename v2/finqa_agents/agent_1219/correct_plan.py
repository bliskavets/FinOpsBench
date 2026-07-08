import argparse
from tools import list_financial_categories, get_amount_for_category_year, calculate_percentage_change


def main():
    parser = argparse.ArgumentParser(description="Compute the required financial percentage answer")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # 1. Discover categories (demonstrates use of discovery tool, even though we know the name)
    categories = list_financial_categories()
    target_category = None
    for cat in categories:
        if cat.lower().startswith("cash provided by operating activities"):
            target_category = cat
            break
    if target_category is None:
        raise ValueError("Required category not found in database")

    # 2. Retrieve amounts for the two consecutive years that the narrative implies (2006 -> 2007)
    amount_2006 = get_amount_for_category_year(target_category, 2006)
    amount_2007 = get_amount_for_category_year(target_category, 2007)

    # 3. Calculate the year-over-year percentage change and format it per reporting convention
    pct_change = calculate_percentage_change(amount_2006, amount_2007)
    answer = f"{pct_change}%"

    # 4. Write result
    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()