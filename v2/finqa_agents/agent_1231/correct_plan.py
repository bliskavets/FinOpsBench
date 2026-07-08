import argparse
from decimal import Decimal, ROUND_HALF_UP

from tools import (
    list_available_equity_award_types,
    get_units_granted_for_award,
    get_fair_value_per_unit_for_award,
)

# ---------------------------------------------------------------------------
# Correct plan (non-agentic)
# ---------------------------------------------------------------------------
# 1. Discover that the only relevant award type for the question is the RSU
#    granted in connection with the IPO.  We obtain the list of award types
#    from the DB just to demonstrate a first hop.
# 2. Use two separate tools – one to fetch the number of RSUs granted and
#    another to fetch the weighted-average grant-date fair value per unit.
# 3. Multiply the two numbers to arrive at total deemed proceeds.
# 4. Round to the nearest whole dollar (standard presentation in such
#    disclosures) using half-up rounding, then output as a plain integer
#    string so that downstream evaluation can do a string comparison.
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute total deemed proceeds from RSUs")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Step 1: retrieve award types and pick RSU. In a richer world there may be
    # multiple types, so this call illustrates discovery.
    award_types = list_available_equity_award_types()
    if "RSU" not in award_types:
        raise RuntimeError("RSU award type not found in the database – cannot proceed")

    award_type = "RSU"

    # Step 2: gather the two key data points.
    rsu_units = get_units_granted_for_award(award_type)  # returns int
    fair_value = get_fair_value_per_unit_for_award(award_type)  # returns float

    # Step 3: compute total deemed proceeds using Decimal for accuracy.
    total = (Decimal(rsu_units) * Decimal(str(fair_value))).quantize(Decimal("1"), rounding=ROUND_HALF_UP)

    # Step 4: write answer
    with open(args.output, "w") as f_out:
        f_out.write(str(total))


if __name__ == "__main__":
    main()