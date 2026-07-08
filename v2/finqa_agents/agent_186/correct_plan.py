import argparse
from tools import (
    get_aum_2015_for_category,
    get_multi_asset_total_2015,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser(description="Compute the percentage share of the 'asset allocation and balanced' AUM within total multi-asset AUM for 2015.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    # 1. Fetch the relevant AUM figures (in millions USD)
    asset_alloc_balanced_aum = get_aum_2015_for_category("asset allocation and balanced")
    multi_asset_total_aum = get_multi_asset_total_2015()

    # 2. Compute the percentage (formatted as a string with two decimals and a % sign)
    answer = calculate_percentage(asset_alloc_balanced_aum, multi_asset_total_aum, precision=2)

    # 3. Persist the answer
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
