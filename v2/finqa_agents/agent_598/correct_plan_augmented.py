import argparse

from tools_augmented import (
    list_acquisitions_with_asset,
    get_asset_amount_for_acquisition,
    get_asset_useful_life,
)

def compute_yearly_amortization(asset_type: str) -> float:
    """Compute yearly amortization expense (in thousands) for a given intangible asset.

    Steps used (mirrors the hops an agent would need):
        1. Identify all acquisitions that contain the target asset type.
        2. For every such acquisition, look-up the allocated amount (in thousands).
        3. Sum the individual amounts to obtain the company-wide carrying amount.
        4. Retrieve the useful life (years) for that asset type.
        5. Divide total amount by useful life to get the annual amortisation expense.
    """

    # 1. Discover relevant acquisitions.
    acquisition_names = list_acquisitions_with_asset(asset_type)
    if not acquisition_names:
        raise ValueError(f"No acquisitions found that include asset type '{asset_type}'.")

    # 2. & 3. Sum up amounts across acquisitions.
    total_amount_thousands = 0.0
    for acq in acquisition_names:
        amt = get_asset_amount_for_acquisition(acq, asset_type)
        if amt is None:
            # This scenario should not occur, but we guard nonetheless.
            continue
        total_amount_thousands += amt

    if total_amount_thousands == 0:
        raise ValueError(f"Unable to locate any monetary amount for asset '{asset_type}'.")

    # 4. Useful life.
    useful_life_years = get_asset_useful_life(asset_type)
    if useful_life_years in (None, 0):
        raise ValueError(
            f"Invalid or non-amortisable useful life for asset '{asset_type}' (years={useful_life_years})."
        )

    # 5. Compute annual amortisation (already in thousands of USD) and round.
    yearly_expense = total_amount_thousands / useful_life_years
    return round(yearly_expense, 1)


def main():
    parser = argparse.ArgumentParser(
        description="Calculate yearly amortization expense (in thousands) for the specified intangible asset."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer (plain text)")
    args = parser.parse_args()

    asset = "customer-related intangible assets"
    answer = compute_yearly_amortization(asset)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
