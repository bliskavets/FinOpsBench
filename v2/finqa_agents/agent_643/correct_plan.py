import argparse
from tools import (
    get_tax_benefit_record,
    get_numeric_field,
    subtract,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute aggregate change in ending balance of gross unrecognized tax benefits between 2012 and 2011 using provided tools."
    )
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Retrieve the tax-benefit records for the two years involved
    # ------------------------------------------------------------------
    rec_2012 = get_tax_benefit_record(2012)
    rec_2011 = get_tax_benefit_record(2011)

    # --------------------------------------------------------------
    # Step 2: Extract the ending_balance values from each year’s row
    # --------------------------------------------------------------
    ending_2012 = get_numeric_field(rec_2012, "ending_balance")
    ending_2011 = get_numeric_field(rec_2011, "ending_balance")

    # ---------------------------------------------------------
    # Step 3: Compute the aggregate change (2012 minus 2011)
    # ---------------------------------------------------------
    change = subtract(ending_2012, ending_2011)

    # ---------------------------------------------------------
    # Step 4: Persist the answer as plain text in the output file
    # ---------------------------------------------------------
    with open(args.output, "w") as f:
        # Cast to int since the balances are given in whole millions
        f.write(str(int(change)))


if __name__ == "__main__":
    main()