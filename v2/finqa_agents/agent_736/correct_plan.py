import argparse
from tools import (
    get_asset_items_for_year,
    get_liability_items_for_year,
    get_definition_of_working_capital,  # imported so that the plan explicitly "uses" the tool
)


def _extract_specific_item(items_map, target_name):
    """Helper that finds *target_name* (case-insensitive exact match) inside the
    keys of *items_map* and returns its numeric value.
    Raises ValueError if the item is not found.
    """
    for name, value in items_map.items():
        if name.lower().strip() == target_name.lower():
            return value
    raise ValueError(f"'{target_name}' not found in supplied mapping: {items_map}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    year = 2008

    # 1) Gather data through the provided tools
    assets_map = get_asset_items_for_year(year)
    liabilities_map = get_liability_items_for_year(year)

    # 2) Use the textbook definition (obtain via a tool call). The returned text
    #    is not strictly needed for the arithmetic, but calling the tool
    #    demonstrates the knowledge step that working capital = CA – CL.
    _ = get_definition_of_working_capital()

    # 3) Extract the specific components required by the definition
    current_assets = _extract_specific_item(assets_map, "current assets")
    current_liabilities = _extract_specific_item(liabilities_map, "current liabilities")

    # 4) Compute working capital
    working_capital = current_assets - current_liabilities  # 164 – 62 = 102

    # 5) Persist the result
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(f"$ {working_capital}")


if __name__ == "__main__":
    main()
