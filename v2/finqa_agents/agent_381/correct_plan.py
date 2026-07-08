import argparse

# Import tools from tools.py
from tools import (
    list_intangible_asset_categories,
    get_useful_life_years,
    calculate_yearly_amortization_rate,
)


def find_trademark_category_name() -> str:
    """Return the exact category name in the DB that corresponds to trademarks.

    We do a case-insensitive search through the available categories so that the
    plan remains agnostic to the precise capitalisation used in the DB.
    """
    categories = list_intangible_asset_categories()
    for name in categories:
        if name.lower() == "trademarks":
            return name  # return the exact spelling stored in the DB
    raise ValueError("No 'trademarks' category found in database")



def main(output_path: str):
    # 1. Discover the exact category label for trademarks
    trademark_label = find_trademark_category_name()

    # 2. Fetch its weighted average useful life (in years)
    useful_life_years = get_useful_life_years(trademark_label)

    # 3. Convert useful life to an average yearly amortisation rate (percentage)
    amortisation_rate = calculate_yearly_amortization_rate(useful_life_years, decimals=1)

    # 4. Persist the answer
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(amortisation_rate)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the average yearly amortisation rate for trademarks.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written")
    args = parser.parse_args()

    main(args.output)
