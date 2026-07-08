import argparse
from tools import (
    get_labor_related_deemed_claim_2013,
    get_total_reorganization_items_2013,
    compute_percentage,
)

def main():
    parser = argparse.ArgumentParser(
        description="Compute the percent of the labor-related deemed claim to the total re-organization costs for 2013."
    )
    parser.add_argument("--output", required=True, help="File path where the answer should be written")
    args = parser.parse_args()

    # Step 1: retrieve the required amounts (in millions USD) via the provided tools
    labor_claim = get_labor_related_deemed_claim_2013()          # 1733
    total_reorg = get_total_reorganization_items_2013()          # 2655

    # Step 2: compute the percentage, rounded to one decimal place
    answer = compute_percentage(labor_claim, total_reorg, precision=1)  # -> "65.3%"

    # Step 3: write the answer to the designated output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
