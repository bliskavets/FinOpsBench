import argparse

# Import augmented toolset abstractions
from tools_augmented import (
    get_component_aum,
    get_category_total_aum,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute what percent of 2014 Multi-Asset AUM was represented by the Asset Allocation and Balanced sleeve "
            "using the AUGMENTED tool layer (multi-table schema)."
        )
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1  Retrieve the granular component AUM (in millions) for 2014
    # ------------------------------------------------------------------
    aab_2014_aum = get_component_aum("Asset Allocation and Balanced", 2014)

    # ------------------------------------------------------------------
    # Step-2  Fetch the roll-up total AUM for the *Multi-Asset* category
    # ------------------------------------------------------------------
    multi_asset_total_2014 = get_category_total_aum("Multi-Asset", 2014)

    # ------------------------------------------------------------------
    # Step-3  Convert to percentage string (two decimals) → e.g. "48.44%"
    # ------------------------------------------------------------------
    answer = calculate_percentage(aab_2014_aum, multi_asset_total_2014, decimals=2)

    # Persist result
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
