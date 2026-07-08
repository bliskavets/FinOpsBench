import argparse

from tools import (
    get_cross_border_total_for_year,
    get_cross_border_percentage_of_total_assets,
    compute_total_consolidated_assets,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Step-1: retrieve raw figures from the database via the provided tools
    cross_border_2006 = get_cross_border_total_for_year(2006)
    pct_of_assets_2006 = get_cross_border_percentage_of_total_assets(2006)

    # Step-2: perform the core financial computation
    total_assets_2006 = compute_total_consolidated_assets(
        cross_border_millions=cross_border_2006, percentage_of_total=pct_of_assets_2006
    )

    # Step-3: format the answer (one decimal place just like the reference answer)
    answer = f"{total_assets_2006:.1f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
