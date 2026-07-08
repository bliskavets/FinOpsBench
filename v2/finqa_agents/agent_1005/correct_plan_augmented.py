import argparse

# Augmented toolset abstractions
from tools_augmented import (
    list_units_for_lessee,
    get_contract_id,
    get_minimum_lease_payment,
)


################################################################################
# Correct plan (augmented version)
# ------------------------------------------------------------------------------
# The goal is to compute what portion of the *total* future minimum lease
# payments for Entergy Louisiana is scheduled within the next 12 months.  The
# disclosure schedule shows that the amount due in fiscal-year 2004 represents
# the next-12-month bucket.  Therefore the percentage we need is:
#
#          payment_due_in_2004 / total_future_minimum_payments * 100
################################################################################

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify the generating unit(s) that belong to the lessee.
    #    Although we *know* from the narrative that Waterford 3 is the
    #    relevant unit, we purposefully run the helper that lists units
    #    so that the reasoning chain mirrors what an agent would do.
    # ------------------------------------------------------------------
    lessee_name = "Entergy Louisiana"
    units = list_units_for_lessee(lessee_name)
    if "Waterford 3" not in units:
        raise RuntimeError("Waterford 3 unit unexpectedly missing from database.")
    unit_name = "Waterford 3"

    # ------------------------------------------------------------------
    # 2. Fetch the unique contract_id that corresponds to the (lessee, unit).
    # ------------------------------------------------------------------
    contract_id = get_contract_id(lessee_name, unit_name)

    # ------------------------------------------------------------------
    # 3. Retrieve the schedule amounts (in thousands of USD).
    # ------------------------------------------------------------------
    payment_next_12m = get_minimum_lease_payment(contract_id, "2004")
    payment_total = get_minimum_lease_payment(contract_id, "total")

    # ------------------------------------------------------------------
    # 4. Compute the percentage share and round to one decimal place.
    # ------------------------------------------------------------------
    portion_pct = round((payment_next_12m / payment_total) * 100, 1)

    # ------------------------------------------------------------------
    # 5. Persist the answer exactly as expected (e.g. "6.7%").
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(f"{portion_pct}%")


if __name__ == "__main__":
    main()