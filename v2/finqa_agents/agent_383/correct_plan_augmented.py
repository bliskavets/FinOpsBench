import argparse
from tools_augmented import (
    search_company,
    get_company_id,
    list_asset_categories,
    list_asset_names_for_company_category,
    get_asset_amount_millions,
)


def find_category_current():
    """Return the canonical category name that represents current assets.
    We deliberately fetch the list from the DB instead of hard-coding the
    string so that the logic stays robust even if the actual name changes
    in the augmented schema.
    """
    categories = list_asset_categories()
    # pick the one that contains the word "current" (case-insensitive)
    for cat in categories:
        if "current" in cat.lower():
            return cat
    raise RuntimeError("No current-asset category found in the database.")


def compute_total_current_assets_for_metropolitan() -> int:
    """Compute the sum of all amounts classified as *current assets* for the
    company whose name contains the keyword "Metropolitan".
    Returns the total as an **integer** number of millions USD.
    """
    # 1) Locate the company
    matches = search_company("metropolitan")
    if not matches:
        raise RuntimeError("Could not locate Metropolitan company in DB.")
    # Assume the first match is the intended one; there should be exactly one.
    company_name = matches[0]
    company_id = get_company_id(company_name)

    # 2) Figure out which category represents current assets
    current_cat = find_category_current()

    # 3) Retrieve all asset names for that company + category
    asset_names = list_asset_names_for_company_category(company_id, current_cat)

    # 4) Sum their numeric amounts
    total = 0
    for name in asset_names:
        total += get_asset_amount_millions(company_id, name)

    # Coerce to int for clean comparison / output
    return int(total)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = compute_total_current_assets_for_metropolitan()

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
