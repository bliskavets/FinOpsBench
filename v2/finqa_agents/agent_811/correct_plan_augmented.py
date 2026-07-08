import argparse

from tools_augmented import (
    find_segment_id,
    find_asset_category_id,
    get_useful_life_years,
    compute_absolute_difference,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to the file where the final answer will be written"
    )
    args = parser.parse_args()

    # ---------------- Step-by-step plan ----------------
    # 1) Identify the segment id for "Primary Metals".
    segment_name = "Primary Metals"
    primary_metals_segment_id = find_segment_id(segment_name)

    # 2) Identify the asset category ids for "software" and
    #    "other_intangible_assets" (case-insensitive helpers do the mapping).
    software_cat_id = find_asset_category_id("software")
    other_intangibles_cat_id = find_asset_category_id("other_intangible_assets")

    # 3) Retrieve the weighted-average useful life (in years) for each category.
    software_years = get_useful_life_years(primary_metals_segment_id, software_cat_id)
    other_intangibles_years = get_useful_life_years(
        primary_metals_segment_id, other_intangibles_cat_id
    )

    # 4) Compute the absolute variation between the two figures.
    variation_years = compute_absolute_difference(other_intangibles_years, software_years)

    # 5) Persist the answer as plain text.
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(str(variation_years))


if __name__ == "__main__":
    main()
