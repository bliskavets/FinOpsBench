import argparse
from pathlib import Path

# Import tools from the augmented toolkit
from tools_augmented import (
    list_years_with_intangible_data,
    get_intangible_components,
    sum_amounts,
    calculate_average,
)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute the average (in thousands) of TOTAL intangible assets for 2011 and 2012 "
            "using the augmented synthetic finance database."
        )
    )
    parser.add_argument(
        "--output", required=True, help="Path where the final answer should be written."
    )
    args = parser.parse_args()

    # --------------------------------------------------------------
    # Step 1 – Discover which years have any intangible data.
    # --------------------------------------------------------------
    available_years = list_years_with_intangible_data()

    # Filter for the two target years only (robust to presence of extra years)
    target_years = [yr for yr in available_years if yr in (2011, 2012)]
    if len(target_years) != 2:
        raise RuntimeError(
            "Augmented DB does not contain the expected data for both 2011 and 2012."
        )

    # --------------------------------------------------------------
    # Step 2 – For each target year, aggregate component amounts to
    #          derive the TOTAL intangible assets figure.
    # --------------------------------------------------------------
    yearly_totals = []
    for year in sorted(target_years):
        components = get_intangible_components(year)
        if not components:
            raise RuntimeError(f"No intangible components found for year {year}.")

        # Extract the numeric values and sum them
        component_values = [amount for _name, amount in components]
        total_for_year = sum_amounts(component_values)
        yearly_totals.append(total_for_year)

    # --------------------------------------------------------------
    # Step 3 – Compute the arithmetic mean across the two years.
    # --------------------------------------------------------------
    average_value = calculate_average(yearly_totals)

    # --------------------------------------------------------------
    # Step 4 – Persist the answer as a plain string.
    # --------------------------------------------------------------
    Path(args.output).write_text(str(average_value), encoding="utf-8")


if __name__ == "__main__":
    main()
