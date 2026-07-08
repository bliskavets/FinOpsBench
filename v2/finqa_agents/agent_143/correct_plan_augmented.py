import argparse
from pathlib import Path

# Import the *augmented* tool set.  We purposefully compose the solution out
# of several small-hop tool invocations instead of taking shortcuts (e.g.
# `get_total_volume_for_product_year`) so that the reference reasoning chain
# is at least two hops long.
from tools_augmented import (
    list_available_products,
    find_areas_with_product_for_year,
    get_forecast_volume,
    get_snapshot_id,
    get_reserve_percentage,
)


# ---------------------------------------------------------------------------
# Core computation
# ---------------------------------------------------------------------------

def compute_unproved_oil_volume() -> int:
    """Return the 2005 oil production forecast that comes from *unproved* reserves.

    Multi-hop reasoning chain:
    1. Verify that "oil" exists as a product in the DB (sanity check).
    2. Retrieve all geographic areas that have a 2005 *oil* forecast.
    3. Query each area individually for its oil forecast volume and sum them.
    4. Obtain the *proved* percentage from the 2004-12-31 reserve snapshot via
       a two-step lookup: snapshot_id -> percentage.
    5. Compute the unproved (100 – proved) share and convert it from % to
       volume.
    6. Round to the nearest integer mmbbl because the expected answer format
       is a whole number.
    """

    # Step 1 – make sure the product code "oil" actually exists (defensive)
    products = [p.lower() for p in list_available_products()]
    if "oil" not in products:
        raise RuntimeError("Product 'oil' not present in the database – cannot proceed.")

    # Step 2 – get the areas that have an oil forecast for 2005
    oil_areas = find_areas_with_product_for_year("oil", 2005)

    # Step 3 – sum their individual volumes
    total_oil_volume = 0.0
    for area in oil_areas:
        total_oil_volume += get_forecast_volume(area, "oil", 2005)

    # Step 4 – fetch proved reserve percentage via snapshot indirection
    snapshot_id = get_snapshot_id("2004-12-31")
    proved_pct = get_reserve_percentage(snapshot_id, "proved")

    # Step 5 – compute unproved share and convert to absolute volume
    unproved_pct = 100.0 - proved_pct
    unproved_volume = total_oil_volume * unproved_pct / 100.0

    # Step 6 – round to nearest integer mmbbl and return as int
    return int(round(unproved_volume))


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main(output_path: Path):
    answer = str(compute_unproved_oil_volume())
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented DB) – compute unproved oil production volume in mmbbls."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written."
    )
    args = parser.parse_args()

    main(Path(args.output))