import argparse
from tools_augmented import list_categories_by_group, sum_balances


def calculate_level3_total_derivatives_net_change(year: int) -> int:
    """Compute net change (ending - beginning) for Level-3 *total* derivatives.

    In the augmented DB there is *no* explicit row for "total_derivatives"; it
    must be derived by summing every category whose `grouping` column equals
    "derivative_component" for the specified year.
    """
    # 1. Discover all categories that make up Level-3 derivative components
    component_categories = list_categories_by_group("derivative_component", year)
    if not component_categories:
        raise RuntimeError(f"No derivative_component categories found for {year}.")

    # 2. Aggregate beginning- and end-of-year balances across those categories
    beginning_sum, ending_sum = sum_balances(component_categories, year)

    # 3. Net change = ending – beginning
    net_change = ending_sum - beginning_sum

    # Return as whole-number millions (int cast replicates rounding toward zero)
    return int(net_change)


def main():
    parser = argparse.ArgumentParser(
        description="Derive Level-3 total-derivative net change for a given year (augmented DB)."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    answer = calculate_level3_total_derivatives_net_change(2013)

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
