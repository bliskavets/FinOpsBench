import argparse
from tools_augmented import (
    get_latest_fiscal_year_for_category,
    get_weighted_average_useful_life_for_category_and_year,
    compute_average,
)

def main():
    parser = argparse.ArgumentParser(
        description="Resolve the average weighted-average useful life for ‘trademarks’ and ‘acquired rights to use technology’ using the augmented toolset."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 – identify the latest fiscal year available for each target
    #          intangible-asset category
    # ------------------------------------------------------------------
    target_categories = [
        "trademarks",
        "acquired rights to use technology",
    ]
    latest_years = {}
    for cat in target_categories:
        latest_years[cat] = get_latest_fiscal_year_for_category(cat)

    # ------------------------------------------------------------------
    # Step 2 – fetch the weighted-average useful life for each category in
    #          its most recent fiscal year
    # ------------------------------------------------------------------
    life_values = []
    for cat in target_categories:
        year = latest_years[cat]
        life = get_weighted_average_useful_life_for_category_and_year(cat, year)
        life_values.append(life)

    # ------------------------------------------------------------------
    # Step 3 – compute the arithmetic average of the two life values
    # ------------------------------------------------------------------
    average_life = compute_average(life_values)

    # ------------------------------------------------------------------
    # Step 4 – format the answer (integer without decimal if .0)
    # ------------------------------------------------------------------
    answer = str(int(average_life)) if average_life.is_integer() else str(average_life)

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()