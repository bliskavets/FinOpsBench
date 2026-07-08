import argparse
from tools import (
    get_min_permitted_percent,
    get_max_permitted_percent,
    calculate_percentage_difference,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the final answer should be written.",
    )
    args = parser.parse_args()

    # Step 1: fetch minimum and maximum permitted percentages for U.S. equities
    asset_name = "U.S. Equities"  # canonical name used in the synthetic DB
    min_pct = get_min_permitted_percent(asset_name)
    max_pct = get_max_permitted_percent(asset_name)

    # Step 2: compute the difference
    diff = calculate_percentage_difference(min_pct, max_pct)

    # Step 3: format as required by the original answer
    answer = f"{diff}%"

    # Persist result
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()