import argparse
from pathlib import Path

from tools import (
    get_available_years_for_first_quarter,
    get_units_granted,
    calculate_average_units,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the output file where the computed answer will be written.",
    )
    args = parser.parse_args()

    # Step 1: Discover which fiscal years have first-quarter grants recorded.
    available_years = set(get_available_years_for_first_quarter())

    # Step 2: According to the question we only care about 2012, 2011 and 2010.
    years_of_interest = [2012, 2011, 2010]

    # Make sure the data we need actually exists in the database. This also
    # future-proofs the script against an augmented database containing many
    # more (potentially distracting) years.
    missing_years = [y for y in years_of_interest if y not in available_years]
    if missing_years:
        raise ValueError(
            f"Grant information for the following required years is missing in the DB: {missing_years}"
        )

    # Step 3: Collect the number of units granted for each relevant year.
    units_per_year = [get_units_granted(year) for year in years_of_interest]

    # Step 4: Compute the integer average of the grants.
    average_units = calculate_average_units(units_per_year)

    # Step 5: Persist the answer so that the evaluation harness can read it.
    output_path = Path(args.output)
    output_path.write_text(str(average_units), encoding="utf-8")


if __name__ == "__main__":
    main()
