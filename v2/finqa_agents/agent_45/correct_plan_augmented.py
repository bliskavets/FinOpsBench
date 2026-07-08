import argparse

from tools_augmented import (
    list_acquisitions_on_date,
    list_asset_categories,
    get_assets_by_category,
    sum_amounts,
    compute_percentage,
)


def choose_acquisition(acquisitions):
    """Pick the ICOS acquisition from a list (case-insensitive match).
    If several match or none match explicitly, return the first element as
    a fallback so the function is resilient to small schema/data changes."""
    for acq in acquisitions:
        if "icos" in acq["company_name"].lower():
            return acq
    # Fallback – just take the first one (should never happen for ground truth)
    return acquisitions[0] if acquisitions else None


def main():
    parser = argparse.ArgumentParser(
        description="Compute % goodwill / total purchase price for 2007-01-29 ICOS acquisition using augmented tools."
    )
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Locate all acquisitions on the target date
    # ------------------------------------------------------------------
    acquisitions = list_acquisitions_on_date("2007-01-29")
    if not acquisitions:
        raise RuntimeError("No acquisitions found for 2007-01-29")

    # ------------------------------------------------------------------
    # 2. Identify the ICOS deal (there are decoy deals on same date!)
    # ------------------------------------------------------------------
    acq = choose_acquisition(acquisitions)
    acquisition_id = acq["id"]
    total_purchase_price = acq["total_purchase_price"]

    # ------------------------------------------------------------------
    # 3. Confirm that the required asset category exists (demonstrates an
    #    extra hop via list_asset_categories, even though not strictly needed)
    # ------------------------------------------------------------------
    categories = [c.lower() for c in list_asset_categories()]
    if "goodwill" not in categories:
        raise RuntimeError("Goodwill category missing in DB – data corrupt")

    # ------------------------------------------------------------------
    # 4. Retrieve the Goodwill assets for this acquisition & sum them
    # ------------------------------------------------------------------
    goodwill_assets = get_assets_by_category(acquisition_id, "Goodwill")
    if not goodwill_assets:
        raise RuntimeError("No goodwill assets found for acquisition id " + str(acquisition_id))

    goodwill_total = sum_amounts(goodwill_assets, value_key="amount")

    # ------------------------------------------------------------------
    # 5. Compute the requested percentage (one decimal place)
    # ------------------------------------------------------------------
    pct = compute_percentage(goodwill_total, total_purchase_price, decimals=1)

    # ------------------------------------------------------------------
    # 6. Output
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(pct))


if __name__ == "__main__":
    main()