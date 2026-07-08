import argparse
from tools_augmented import (
    get_category_code,
    list_committed_amounts,
    sum_amounts,
    get_total_obligations,
    calculate_percentage,
)


def compute_percentage_purchase_obligations_2010() -> str:
    """Compute what percentage of 2010 aggregate contractual obligations is purchase-related."""

    fiscal_year = 2010

    # 1) Resolve the short code for the "purchase_obligations" category.
    purchase_code = get_category_code("purchase_obligations")

    # 2) Retrieve *committed* sub-amounts for that category & year.
    committed_rows = list_committed_amounts(purchase_code, fiscal_year)
    # committed_rows -> List[Tuple[subcategory:str, amount_mm:float]]

    # 3) Aggregate the amounts across sub-categories (e.g., raw_materials + services).
    committed_amounts = [row[1] for row in committed_rows]
    total_purchase_mm = sum_amounts(committed_amounts)

    # 4) Fetch the company-wide aggregate contractual obligations for the same year.
    total_aggregate_mm = get_total_obligations(fiscal_year)

    # 5) Calculate the percentage and round to whole number.
    pct_whole = calculate_percentage(total_purchase_mm, total_aggregate_mm, round_to=0)

    return f"{int(pct_whole)}%"


def main():
    parser = argparse.ArgumentParser(description="Compute % of purchase obligations (augmented DB).")
    parser.add_argument("--output", required=True, help="File to write the final answer.")
    args = parser.parse_args()

    answer = compute_percentage_purchase_obligations_2010()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
