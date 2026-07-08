import argparse

from tools import (
    get_net_earnings_for_year,
    get_total_assets_for_year,
    calculate_return_on_assets,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-by-step solution using the provided tools
    # ------------------------------------------------------------------
    target_year = 2010

    # 1) Retrieve the required raw figures from the database via tools
    net_earnings = get_net_earnings_for_year(target_year)
    total_assets = get_total_assets_for_year(target_year)

    # 2) Compute Return on Assets (ROA)
    roa_percentage = calculate_return_on_assets(net_earnings, total_assets)

    # 3) Format the answer according to the question requirements
    answer = f"{roa_percentage}%"

    # 4) Persist the answer so the evaluation script can read it
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
