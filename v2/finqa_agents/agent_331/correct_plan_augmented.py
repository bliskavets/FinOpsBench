import argparse
from tools_augmented import (
    get_rating_bucket_id,
    get_calendar_year_id,
    get_exposure_net_usd,
    get_year_total_exposure_usd,
)


def main():
    """Derive the requested percentage using the *augmented* tool-set.

    The plan deliberately chains several small tools so that the agent that
    imitates this logic will need to compose multiple function calls.
    Steps:
        1. Convert human descriptors (year, rating bucket) → internal IDs.
        2. Retrieve the numeric exposure for the target bucket.
        3. Retrieve the numeric total exposure for the same year.
        4. Compute ratio and format as a percentage with one decimal place.
    """
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented) – compute exposure percentage.")
    parser.add_argument("--output", required=True, help="File to write answer to.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify internal DB IDs needed for the look-ups
    # ------------------------------------------------------------------
    TARGET_YEAR = 2014
    TARGET_BUCKET = "a+/a1 to a-/a3"

    bucket_id = get_rating_bucket_id(TARGET_BUCKET)
    year_id = get_calendar_year_id(TARGET_YEAR)

    # ------------------------------------------------------------------
    # 2. Fetch numeric values (two separate tool calls)
    # ------------------------------------------------------------------
    bucket_exposure = get_exposure_net_usd(bucket_id, year_id)
    total_exposure = get_year_total_exposure_usd(year_id)

    # ------------------------------------------------------------------
    # 3. Compute desired percentage
    # ------------------------------------------------------------------
    percentage = bucket_exposure / total_exposure * 100.0
    answer = f"{percentage:.1f}%"  # Expected: 23.5%

    # ------------------------------------------------------------------
    # 4. Persist answer to requested path
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
