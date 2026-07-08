import argparse

from tools_augmented import (
    search_acquisitions,
    filter_by_year_and_class,
    get_inflow_amount_for_acquisition,
    compare_numbers,
)


# ---------------------------------------------------------------------------
# Helper utilities internal to this script (NOT agent-facing)
# ---------------------------------------------------------------------------


def _fetch_specific_inflow(keyword: str, year: int, asset_class: str) -> float:
    """Return the *inflow amount* for an acquisition that matches all three
    criteria:
        • *keyword*  – text contained in the acquisition description / label / counter-party
        • *year*     – acquisition year
        • *asset_class* – name of the asset class (case-insensitive)

    Steps (mirrors the intended agent reasoning path):
        1. Use *search_acquisitions* to obtain a candidate ID list (textual match).
        2. Narrow that list via *filter_by_year_and_class*.
        3. For the first remaining ID, pull the inflow amount via
           *get_inflow_amount_for_acquisition*.
    """

    # Step-1  – free-text search (may return many IDs)
    ids = search_acquisitions(keyword)

    # Step-2  – prune by year + asset-class
    ids = filter_by_year_and_class(ids, year, asset_class)

    if not ids:
        raise ValueError(
            f"No acquisition found for keyword='{keyword}', year={year}, asset_class='{asset_class}'."
        )

    # Step-3  – obtain the inflow amount (the DB guarantees uniqueness for our dataset)
    inflow = get_inflow_amount_for_acquisition(ids[0])
    return inflow


# ---------------------------------------------------------------------------
# main() — produces the final answer
# ---------------------------------------------------------------------------

def main(output_path: str):
    # Fetch inflow for the fixed-income Deutsche AWM stable-value deal
    fixed_income_inflow = _fetch_specific_inflow(
        keyword="stable value", year=2014, asset_class="Fixed Income"
    )

    # Fetch inflow for the liquidity-products RBS AM money-market-funds deal
    liquidity_inflow = _fetch_specific_inflow(
        keyword="money-market", year=2014, asset_class="Liquidity Products"
    )

    # Compare the two numbers (want to know if fixed-income inflow > liquidity inflow)
    fixed_gt_liquidity = compare_numbers(fixed_income_inflow, liquidity_inflow, ">")

    answer = "yes" if fixed_gt_liquidity else "no"

    # Persist result
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the answer using augmented tools")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    main(args.output)
