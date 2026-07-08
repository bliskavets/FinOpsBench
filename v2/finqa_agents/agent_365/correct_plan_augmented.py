import argparse

from tools_augmented import (
    get_gross_operating_lease_payment,
    get_sublease_income,
    compute_net_operating_lease_payment,
    subtract_values,
)


def main():
    parser = argparse.ArgumentParser(description="Compute the decrease in future minimum rental payments between 2008 and 2009 using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # Step 1 – Fetch raw data for each year (two separate tool calls/year)
    # ---------------------------------------------------------------------
    gross_2008 = get_gross_operating_lease_payment(2008)
    sublease_2008 = get_sublease_income(2008)

    gross_2009 = get_gross_operating_lease_payment(2009)
    sublease_2009 = get_sublease_income(2009)

    # ---------------------------------------------------------------------
    # Step 2 – Convert gross figures to net figures (another hop per year)
    # ---------------------------------------------------------------------
    net_2008 = compute_net_operating_lease_payment(gross_2008, sublease_2008)
    net_2009 = compute_net_operating_lease_payment(gross_2009, sublease_2009)

    # ---------------------------------------------------------------------
    # Step 3 – Compute the decrease between the two net amounts
    # ---------------------------------------------------------------------
    decrease = subtract_values(net_2008, net_2009)

    # ---------------------------------------------------------------------
    # Step 4 – Persist result
    # ---------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(decrease))


if __name__ == "__main__":
    main()
