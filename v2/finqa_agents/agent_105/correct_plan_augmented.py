import argparse
from tools_augmented import (
    list_core_reorganization_categories,
    get_reorganization_amount,
    sum_amounts,
    compute_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percent of the 2013 labour-related deemed claim \n                     relative to total re-organisation costs using the *augmented* tools."
    )
    parser.add_argument("--output", required=True, help="Path to the file that will store the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 – Identify which line-item categories constitute total re-org
    # ------------------------------------------------------------------
    core_categories = list_core_reorganization_categories()
    target_year = 2013

    # ------------------------------------------------------------------
    # Step 2 – Fetch the amount for each category for the chosen year
    # ------------------------------------------------------------------
    amounts = [get_reorganization_amount(target_year, cat) for cat in core_categories]

    # ------------------------------------------------------------------
    # Step 3 – Compute the total re-organisation cost (denominator)
    # ------------------------------------------------------------------
    total_reorg_cost = sum_amounts(amounts)

    # ------------------------------------------------------------------
    # Step 4 – Retrieve the numerator (labour-related deemed claim)
    # ------------------------------------------------------------------
    labour_claim = get_reorganization_amount(target_year, "labour_related_deemed_claim")

    # ------------------------------------------------------------------
    # Step 5 – Calculate the desired percentage (rounded to 1 decimal place)
    # ------------------------------------------------------------------
    answer_str = compute_percentage(labour_claim, total_reorg_cost, precision=1)

    # ------------------------------------------------------------------
    # Step 6 – Persist the answer so the evaluator can read it later
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer_str)


if __name__ == "__main__":
    main()
