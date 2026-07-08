import argparse

# Import the augmented tool-kit abstractions
from tools_augmented import (
    list_years_with_financial_data,
    get_category_components,
    get_component_year_end_balance,
)

CATEGORY = "litigation_settlements"
START_YEAR = 2006
END_YEAR = 2007


def compute_category_total_for_year(category: str, year: int) -> int:
    """Sum all component balances that belong to *category* at year-end *year*."""
    components = get_category_components(category)
    return sum(get_component_year_end_balance(component, year) for component in components)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # Guard-check that both years are present in the DB – one extra hop of reasoning.
    available_years = list_years_with_financial_data()
    if START_YEAR not in available_years or END_YEAR not in available_years:
        raise RuntimeError("Necessary financial years are missing from the database.")

    start_balance = compute_category_total_for_year(CATEGORY, START_YEAR)
    end_balance = compute_category_total_for_year(CATEGORY, END_YEAR)
    net_change = end_balance - start_balance  # positive if increased, negative if decreased

    with open(args.output, "w") as f:
        f.write(str(net_change))


if __name__ == "__main__":
    main()
