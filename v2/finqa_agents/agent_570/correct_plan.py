import argparse

from tools import (
    get_annual_net_revenue,
    list_years_with_revenue,
    calculate_difference,
)

def main():
    parser = argparse.ArgumentParser(
        description="Derive the net change in net revenue from 2009 to 2010 using the available tools."
    )
    parser.add_argument(
        "--output", required=True, help="Destination file where the computed answer will be written."
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Discover which fiscal years have data in the DB.
    # ------------------------------------------------------------------
    years_available = list_years_with_revenue()

    # The problem explicitly asks for the change between 2009 and 2010.
    if 2009 not in years_available or 2010 not in years_available:
        raise ValueError("Required fiscal years (2009 & 2010) are not present in the database.")

    # ------------------------------------------------------------------
    # Step 2: Retrieve the net revenue figures for the target years.
    # ------------------------------------------------------------------
    revenue_2009 = get_annual_net_revenue(2009)
    revenue_2010 = get_annual_net_revenue(2010)

    # ------------------------------------------------------------------
    # Step 3: Compute the net change using the provided utility.
    # ------------------------------------------------------------------
    net_change = calculate_difference(revenue_2010, revenue_2009)

    # ------------------------------------------------------------------
    # Step 4: Persist the result to the designated output file.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(net_change))


if __name__ == "__main__":
    main()
