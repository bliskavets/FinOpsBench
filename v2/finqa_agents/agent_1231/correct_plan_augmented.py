import argparse
from decimal import Decimal, ROUND_HALF_UP

from tools_augmented import (
    list_equity_award_types,
    get_award_ids_by_type,
    get_award_overview,
    list_price_types_for_award,
    get_price_for_award,
)

# ---------------------------------------------------------------------------
# correct_plan_augmented.py
# ---------------------------------------------------------------------------
# This script reproduces, step-by-step, the reasoning path an ideal agent
# should follow inside the *augmented* environment in order to reach the
# final answer (24 123 727).  It purposefully chains several tools so that
# the trajectory remains multi-hop:
#   1. Discover the available equity-award types → choose "RSU".
#   2. Retrieve the award_id(s) for that type – there is exactly one in the
#      authoritative dataset (the IPO grant), but the logic is generic.
#   3. Pull a basic overview for the chosen award to obtain total_units.
#   4. Inspect which price_type values exist for this award and select the
#      canonical "grant_date_fair_value".
#   5. Fetch that price, multiply by units, round to the nearest whole
#      dollar (half-up) and output.
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute total deemed proceeds from IPO RSU grant (augmented DB)")
    parser.add_argument("--output", required=True, help="File path where the answer will be written")
    args = parser.parse_args()

    # Step 1 – discover award types and ensure RSU exists.
    award_types = list_equity_award_types()
    if "RSU" not in award_types:
        raise RuntimeError("RSU award type not found – cannot solve the task")

    # Step 2 – get award_id for the RSU grant.  If multiple, pick the one
    # whose name contains the substring "IPO"; else fall back to the first.
    rsu_award_ids = get_award_ids_by_type("RSU")
    if not rsu_award_ids:
        raise RuntimeError("No RSU awards present – inconsistent DB state")

    if len(rsu_award_ids) == 1:
        award_id = rsu_award_ids[0]
    else:
        # Search for IPO-labelled grant as a safety net.
        candidate = None
        for aid in rsu_award_ids:
            overview = get_award_overview(aid)
            if "ipo" in overview["grant_name"].lower():
                candidate = aid
                break
        award_id = candidate if candidate is not None else rsu_award_ids[0]

    # Step 3 – obtain total units granted for this award.
    overview = get_award_overview(award_id)
    total_units = overview["total_units"]  # int

    # Step 4 – determine the correct price_type to use.
    price_types = list_price_types_for_award(award_id)
    if "grant_date_fair_value" not in price_types:
        raise RuntimeError("Expected price_type 'grant_date_fair_value' not available for award_id %s" % award_id)

    # Step 5 – pull the price and compute proceeds.
    price_per_unit = get_price_for_award(award_id, "grant_date_fair_value")  # float
    total_proceeds = (Decimal(total_units) * Decimal(str(price_per_unit))).quantize(Decimal("1"), rounding=ROUND_HALF_UP)

    # Write answer.
    with open(args.output, "w") as f_out:
        f_out.write(str(total_proceeds))


if __name__ == "__main__":
    main()
