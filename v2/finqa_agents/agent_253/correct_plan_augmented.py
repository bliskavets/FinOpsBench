import argparse
from tools_augmented import (
    get_region_id,
    get_period_id,
    get_projection,
    convert_to_usd,
    calculate_average_annual,
)


###############################################################################
# Helper – single-purpose routine that chains the tools in the *expected* way #
###############################################################################

def average_international_2025_2029() -> float:
    """Compute the average yearly *international* projected benefit payment
    for the 2025-2029 period using the tool layer exclusively.
    """

    # --- 1. Resolve the logical entities to their internal identifiers --------
    region_id = get_region_id("International")
    if region_id is None:
        raise RuntimeError("Region 'International' not found in DB")

    period_id = get_period_id(2025, 2029)
    if period_id is None:
        raise RuntimeError("Period 2025-2029 not present in DB")

    # --- 2. Pull the projection (amount + currency) ---------------------------
    proj = get_projection(region_id, period_id)
    if proj is None:
        raise RuntimeError("No projection data for International 2025-2029")

    amount = proj["amount"]
    currency = proj["currency"]

    # --- 3. Ensure the amount is in USD --------------------------------------
    # (Some rows are in EUR.  We convert if necessary.)
    if currency.upper() != "USD":
        # Use the first year of the span as the FX lookup key; any year would
        # work because all rates USD⇆EUR for 2025-2029 exist.
        amount = convert_to_usd(amount, 2025, currency)

    # --- 4. Derive the average annual value ----------------------------------
    avg_amount = calculate_average_annual(amount, 2025, 2029)
    return avg_amount


#############################
# CLI wrapper / entry point #
#############################

def main(out_path: str):
    result = average_international_2025_2029()
    with open(out_path, "w") as fp:
        fp.write(str(result))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()
    main(args.output)
