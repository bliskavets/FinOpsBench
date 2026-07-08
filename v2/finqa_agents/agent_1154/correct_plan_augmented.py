import argparse
from tools_augmented import (
    list_components_for_category,
    get_component_amount,
    sum_numbers,
    get_total_amount,
    compute_percentage,
)


def main(output_path: str):
    """Deterministic script that re-derives the answer using ONLY the public
    helper functions exposed in tools_augmented.py.  No hidden constants.
    """

    target_year = 2015
    target_category = "removal costs recovered through rates"

    # 1) Discover every component that makes up the requested category.
    components = list_components_for_category(target_category)
    if not components:
        raise RuntimeError(f"No components found for category '{target_category}'.")

    # 2) Pull the numeric amount for EACH component for the desired year.
    component_amounts = []
    for comp_name in components:
        amt = get_component_amount(target_year, comp_name)
        if amt is None:
            raise RuntimeError(f"Missing amount for component '{comp_name}' in {target_year}.")
        component_amounts.append(amt)

    # 3) Aggregate the component figures → total removal costs for the year.
    total_removal_costs = sum_numbers(component_amounts)

    # 4) Obtain the already-prepared grand total of regulatory liabilities.
    total_reg_liab = get_total_amount(target_year, "total regulatory liabilities")
    if total_reg_liab is None:
        raise RuntimeError(f"Total regulatory liabilities for {target_year} not found.")

    # 5) Convert to percentage with the correct precision.
    pct_value = compute_percentage(total_removal_costs, total_reg_liab, decimals=1)

    # 6) Produce the final answer exactly as expected (e.g., "77.4%").
    answer_str = f"{pct_value}%"

    with open(output_path, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the computed answer")
    args = parser.parse_args()
    main(args.output)
