import argparse

from tools_augmented import (
    fetch_category_id_by_code,
    fetch_yearly_amount,
    convert_to_millions,
    is_first_number_greater,
)


def main(output_path: str):
    """Determine whether, for 2017, available-for-sale (AFS) securities on
    average were greater than held-to-maturity (HTM) securities.

    The function follows a multi-hop chain using the *augmented* toolset:
    1. Map the human-readable codes ("AFS", "HTM") onto their internal
       category IDs.
    2. Retrieve the raw stored amount and its unit for each category.
    3. Convert both figures to *millions of USD* so they share the same
       scale.
    4. Compare the numbers and craft the required "yes"/"no" answer.
    """

    target_year = 2017

    # ------------------------------------------------------------------
    # 1. Category IDs
    # ------------------------------------------------------------------
    afs_cat_id = fetch_category_id_by_code("AFS")
    htm_cat_id = fetch_category_id_by_code("HTM")
    if afs_cat_id is None or htm_cat_id is None:
        raise RuntimeError("Failed to resolve category IDs for AFS/HTM.")

    # ------------------------------------------------------------------
    # 2. Raw yearly amounts
    # ------------------------------------------------------------------
    afs_raw = fetch_yearly_amount(target_year, afs_cat_id)
    htm_raw = fetch_yearly_amount(target_year, htm_cat_id)
    if afs_raw is None or htm_raw is None:
        raise RuntimeError("Yearly amount missing for one of the categories.")

    afs_amount_raw, afs_unit = afs_raw
    htm_amount_raw, htm_unit = htm_raw

    # ------------------------------------------------------------------
    # 3. Normalise to millions of USD
    # ------------------------------------------------------------------
    afs_millions = convert_to_millions(afs_amount_raw, afs_unit)
    htm_millions = convert_to_millions(htm_amount_raw, htm_unit)

    # ------------------------------------------------------------------
    # 4. Compare
    # ------------------------------------------------------------------
    afs_gt_htm = is_first_number_greater(afs_millions, htm_millions)
    answer = "yes" if afs_gt_htm else "no"

    # ------------------------------------------------------------------
    # 5. Persist answer
    # ------------------------------------------------------------------
    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    main(args.output)
