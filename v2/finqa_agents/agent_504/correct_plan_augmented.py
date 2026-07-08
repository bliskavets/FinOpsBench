import argparse

from tools_augmented import (
    list_all_acquisitions,
    find_acquisitions_by_keyword,
    get_metric_for_acquisition,
    calculate_ratio,
    round_to_one_decimal,
)


TARGET_KEYWORD = "winkler"  # distinctive keyword inside the target acquisition name


def _identify_target_acquisition() -> str:
    """Return the exact acquisition name that contains the critical metrics.

    Strategy:
    1. Search acquisitions whose name/description contains a distinguishing
       keyword (here we know the narrative references the *Mark Winkler* portfolio).
    2. If multiple candidates are returned, pick the first (deterministic order
       defined by SQL query in the tool implementation).
    3. Fall back to a manual scan of *all* acquisitions if the keyword lookup
       unexpectedly fails (extra safety guard).
    """
    candidates = find_acquisitions_by_keyword(TARGET_KEYWORD)
    if candidates:
        return candidates[0]

    # Safety fallback ─ perform a linear scan
    for name in list_all_acquisitions():
        if TARGET_KEYWORD.lower() in name.lower():
            return name

    raise RuntimeError("Unable to locate the target acquisition containing the required metrics.")


def main():
    parser = argparse.ArgumentParser(
        description="Compute the ratio of total real estate investments to total assets acquired for the Mark Winkler acquisition."
    )
    parser.add_argument("--output", required=True, help="File where the final answer should be stored")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1. Identify the relevant acquisition record
    # ---------------------------------------------------------------------
    acquisition_name = _identify_target_acquisition()

    # ---------------------------------------------------------------------
    # 2. Retrieve the two financial metrics needed for the ratio
    # ---------------------------------------------------------------------
    total_re_investments = get_metric_for_acquisition(
        acquisition_name, "total real estate investments"
    )
    total_assets_acquired = get_metric_for_acquisition(
        acquisition_name, "total assets acquired"
    )

    # ---------------------------------------------------------------------
    # 3. Calculate the percentage and round as per reporting convention
    # ---------------------------------------------------------------------
    percentage_raw = calculate_ratio(total_re_investments, total_assets_acquired)
    percentage_rounded = round_to_one_decimal(percentage_raw)

    answer = f"{percentage_rounded}%"

    # ---------------------------------------------------------------------
    # 4. Persist the answer for downstream evaluation harness
    # ---------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
