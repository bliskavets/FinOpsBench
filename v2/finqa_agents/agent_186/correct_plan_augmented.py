import argparse
from tools_augmented import (
    list_subcategories,
    get_year_end_aum,
    aggregate_aum,
    calculate_percentage,
)


def compute_answer() -> str:
    """Compute the share of the *Asset Allocation and Balanced* bucket within
    the *Multi-Asset* total for 2015 using the higher-level augmented tools.
    """
    # 1️⃣ Discover what sits under the parent "multi-asset" ------------------
    children = list_subcategories("multi-asset")

    # 2️⃣ Obtain (and implicitly verify) the figure for the target leaf -------
    asset_alloc_balanced_aum = get_year_end_aum("asset allocation and balanced", 2015)
    if asset_alloc_balanced_aum is None:
        raise RuntimeError("AUM for 'asset allocation and balanced' (2015) not found in DB.")

    # 3️⃣ Compute the total AUM for *all* sub-categories of multi-asset --------
    multi_asset_total_aum = aggregate_aum(children, 2015)
    if multi_asset_total_aum == 0:
        raise RuntimeError("Aggregated multi-asset AUM came out as zero – something is wrong.")

    # 4️⃣ Convert to percentage with two-decimal precision --------------------
    return calculate_percentage(asset_alloc_balanced_aum, multi_asset_total_aum, precision=2)


def main():
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented): compute what percent of the multi-asset AUM comes from the Asset Allocation and Balanced section.")
    parser.add_argument("--output", required=True, help="File where the computed answer will be written")
    args = parser.parse_args()

    answer = compute_answer()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
