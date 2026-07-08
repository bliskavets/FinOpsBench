import argparse


def compute_percentage():
    """Compute the percentage of 2009 lease payments relative to total future minimum lease payments.

    The calculation is based on the table that accompanies the scenario description.
    We sum 2009 operating and capital lease amounts and divide that by the sum of
    total minimum lease payments for operating and capital leases.
    """
    # Table values extracted from the scenario (all numbers are in millions of dollars)
    table = {
        "2009": {"operating": 657, "capital": 188},
        "total_minimum_lease_payments": {"operating": 5909, "capital": 1898},
    }

    payments_2009 = table["2009"]["operating"] + table["2009"]["capital"]
    total_payments = (
        table["total_minimum_lease_payments"]["operating"]
        + table["total_minimum_lease_payments"]["capital"]
    )

    percentage = payments_2009 / total_payments * 100
    # Round to one decimal place to match the formatting in the expected answer
    return f"{percentage:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Initial solution for lease payment percentage question.")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    answer = compute_percentage()

    # Write the answer to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()