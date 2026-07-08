import argparse

from tools_augmented import (
    search_valuation_descriptions,
    get_valuation_amount_millions,
    search_asset_descriptions,
    get_asset_book_value_millions,
    list_equity_unit_snapshots,
    get_units_outstanding_by_registry,
)

# -----------------------------------------------------------------------------
# correct_plan_augmented.py
# -----------------------------------------------------------------------------
# This script follows a multi-hop chain of reasoning – using ONLY the public
# helpers exposed in tools_augmented.py – to answer the question:
#   "According to line 1, how much is each individual HEP common unit worth?"
# -----------------------------------------------------------------------------


def compute_per_unit_value() -> float:
    """Derive the USD value of a single HEP common unit (rounded to 2 decimals)."""

    # ------------------------------------------------------------------
    # Step 1 – Obtain the aggregate fair value (in millions USD) that the
    # narrative attributes to *all* HEP common units.
    #   – We first have to locate the correct `valuation_id` through a
    #     free-text search over the descriptions.
    # ------------------------------------------------------------------
    candidates = search_valuation_descriptions("HEP common units – aggregate fair value")
    if not candidates:
        raise RuntimeError("Required valuation entry not found in DB.")

    valuation_id = candidates[0][0]  # (valuation_id, description)
    fair_value_m = get_valuation_amount_millions(valuation_id)

    # ------------------------------------------------------------------
    # Step 2 – Obtain the book value (in millions USD) of the properties &
    # equipment that belong to the Rio Grande discontinued operation.
    #   – Again, we must first discover the `asset_id` via text search.
    # ------------------------------------------------------------------
    asset_matches = search_asset_descriptions("Rio Grande – properties & equipment")
    if not asset_matches:
        raise RuntimeError("Required asset entry not found in DB.")

    asset_id = asset_matches[0][0]
    props_equipment_m = get_asset_book_value_millions(asset_id)

    # ------------------------------------------------------------------
    # Step 3 – Retrieve the most recent snapshot (status = 'active') of the
    # number of outstanding *Common* units and read the actual unit count.
    # ------------------------------------------------------------------
    snapshots = list_equity_unit_snapshots("Common", status="active")
    if not snapshots:
        raise RuntimeError("Active snapshot for Common units not found.")

    registry_id = snapshots[0][0]  # (registry_id, units_outstanding, effective_date)
    total_units = get_units_outstanding_by_registry(registry_id)

    # ------------------------------------------------------------------
    # Step 4 – Compute the per-unit value.
    # ------------------------------------------------------------------
    per_unit_usd = round((fair_value_m - props_equipment_m) * 1_000_000 / total_units, 2)
    return per_unit_usd


def main():
    parser = argparse.ArgumentParser(description="Compute value per HEP common unit using augmented tools.")
    parser.add_argument("--output", required=True, help="Destination file for the answer.")
    args = parser.parse_args()

    answer = compute_per_unit_value()

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(str(answer))


if __name__ == "__main__":
    main()