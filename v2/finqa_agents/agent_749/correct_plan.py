import argparse
from tools import (
    list_available_fiscal_years,
    get_dso_for_year,
    calculate_difference,
)


def main():
    """Follow a multi-hop plan using the exposed tools to obtain the answer.

    1. Discover which fiscal years have DSO data (list_available_fiscal_years).
    2. Retrieve the DSO values for 2006 and 2005 (get_dso_for_year).
    3. Compute the year-over-year change (calculate_difference).
    4. Persist the result to the requested output location.
    """

    parser = argparse.ArgumentParser(
        description="Compute the change in Days Sales Outstanding between 2005 and 2006 using provided tools."  # noqa: E501
    )
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Discover available years to make sure the required data exist.
    # ------------------------------------------------------------------
    years = list_available_fiscal_years()
    if not {2005, 2006}.issubset(years):
        raise RuntimeError("Required fiscal years 2005 and 2006 are not available in the database.")

    # ------------------------------------------------------------------
    # Step 2: Fetch individual DSO figures.
    # ------------------------------------------------------------------
    dso_2006 = get_dso_for_year(2006)
    dso_2005 = get_dso_for_year(2005)

    # ------------------------------------------------------------------
    # Step 3: Calculate the difference (2006 − 2005).
    # ------------------------------------------------------------------
    change = calculate_difference(dso_2006, dso_2005)

    # ------------------------------------------------------------------
    # Step 4: Persist the answer.
    # ------------------------------------------------------------------
    with open(args.output, "w") as fh:
        fh.write(str(change))


if __name__ == "__main__":
    main()