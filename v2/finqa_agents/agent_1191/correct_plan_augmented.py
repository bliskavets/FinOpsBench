import argparse
from tools_augmented import (
    list_assets_with_impairments,
    get_impairment_amount,
    get_total_impairments,
    find_asset_id,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer string should be written")
    args = parser.parse_args()

    fiscal_year = 2010

    # 1. Discover what assets actually incurred impairments in 2010.
    impaired_assets = list_assets_with_impairments(fiscal_year)

    #   ‣ Validate that "Deepwater" is indeed among the assets so that we do not
    #     silently compute a wrong result if something in the DB changed.
    if "Deepwater" not in impaired_assets:
        raise RuntimeError("Deepwater not found in 2010 impairment list – DB inconsistency.")

    # 2. Optional sanity-check: ensure the asset exists by resolving its internal ID.
    #    (This step is not strictly needed for the math but demonstrates that the
    #    augmented tool chain can be composed.)
    deepwater_id = find_asset_id("Deepwater")
    if deepwater_id <= 0:
        raise RuntimeError("Could not resolve internal ID for Deepwater – DB inconsistency.")

    # 3. Retrieve impairment amount for Deepwater in that year (all impairment types).
    deepwater_amount = get_impairment_amount("Deepwater", fiscal_year)

    # 4. Retrieve total impairments across all assets in 2010.
    total_impairments = get_total_impairments(fiscal_year)

    if total_impairments == 0:
        raise ValueError("Total impairments for 2010 returned 0 – cannot compute percentage.")

    # 5. Compute Deepwater's share as a percentage of the total.
    percentage = (deepwater_amount / total_impairments) * 100
    percentage_rounded = round(percentage, 1)

    answer_str = f"{percentage_rounded}%"  # Expected: "19.5%"

    # 6. Persist the answer.
    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
