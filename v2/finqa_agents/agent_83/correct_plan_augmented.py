import argparse
from tools_augmented import (
    list_categories_for_year,
    list_components,
    get_component_amount,
    get_year_total_reorg_amount,
    compute_percentage,
)


def main(output_path: str):
    """Derive the percentage of labour-related deemed claims within 2013 total reorg items.

    The augmented DB scatters the labour category across several component rows,
    therefore we must:
      1. Identify the correct category name for the year 2013 (search for
         keywords rather than hard-coding the string).
      2. Retrieve each component amount under the category and sum them.
      3. Obtain the grand total reorganisation amount for 2013.
      4. Compute the percentage to one decimal place and write it out.
    """

    target_year = 2013

    # ------------------------------------------------------------------
    # 1. Discover the exact category name matching the labour-related deemed claim
    # ------------------------------------------------------------------
    labour_category = None
    for cat in list_categories_for_year(target_year):
        lower = cat.lower()
        if "labor" in lower and "deemed" in lower:
            labour_category = cat
            break

    if labour_category is None:
        raise RuntimeError("Could not locate labour-related deemed claim category for 2013")

    # ------------------------------------------------------------------
    # 2. Sum all component amounts inside the category for 2013
    # ------------------------------------------------------------------
    total_labour_amount = 0.0
    for comp in list_components(labour_category, target_year):
        amt = get_component_amount(labour_category, comp, target_year)
        if amt is None:
            raise RuntimeError(f"Missing amount for component '{comp}' in category '{labour_category}'")
        total_labour_amount += amt

    # ------------------------------------------------------------------
    # 3. Fetch the grand total reorganisation amount for 2013
    # ------------------------------------------------------------------
    grand_total = get_year_total_reorg_amount(target_year)
    if grand_total is None:
        raise RuntimeError("Total reorganisation amount for 2013 not found in DB")

    # ------------------------------------------------------------------
    # 4. Compute the percentage (one decimal place as per expected answer)
    # ------------------------------------------------------------------
    answer = compute_percentage(total_labour_amount, grand_total, digits=1)

    # ------------------------------------------------------------------
    # 5. Persist the answer
    # ------------------------------------------------------------------
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()
    main(args.output)
