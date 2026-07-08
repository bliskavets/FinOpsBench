import argparse

# Import the abstractions (tools) built on top of the synthetic database
from tools import (
    get_component_aum,
    get_total_multi_asset_aum,
    calculate_percentage,
)

def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute the share of Asset Allocation and Balanced AUM inside total multi-asset AUM "
            "for the year 2014 using the provided financial tools."
        )
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # Step 1: Fetch the 2014 AUM value for the specific sleeve
    asset_alloc_balanced_aum_2014 = get_component_aum("asset allocation and balanced", 2014)

    # Step 2: Fetch the total multi-asset AUM for 2014
    total_multi_asset_aum_2014 = get_total_multi_asset_aum(2014)

    # Step 3: Calculate the percentage share
    answer = calculate_percentage(asset_alloc_balanced_aum_2014, total_multi_asset_aum_2014, decimals=2)

    # Output the result
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
