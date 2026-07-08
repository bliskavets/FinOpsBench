import argparse

from tools_augmented import (
    get_metric_id,
    get_year_id,
    get_financing_amount,
    compute_ratio,
)


def main(output_path: str):
    """Compute the ratio (2010) of *securities borrowed* to *securities loaned*.

    The augmented tool-set requires a 3-step retrieval workflow:
        1. Resolve the textual metric names to their surrogate keys (metric_id).
        2. Resolve the calendar year (2010) to its surrogate key (year_id).
        3. Query the *financing_amounts* fact table using those IDs.

    Once both numeric amounts are obtained, the ratio is calculated via the
    dedicated helper `compute_ratio` and persisted to *output_path*.
    """

    # ------------------------------------------------------------------
    # 1. Resolve dimension IDs
    # ------------------------------------------------------------------
    metric_id_borrowed = get_metric_id("securities borrowed")
    metric_id_loaned = get_metric_id("securities loaned")
    year_id_2010 = get_year_id(2010)

    # ------------------------------------------------------------------
    # 2. Fetch the numeric amounts (millions)
    # ------------------------------------------------------------------
    amount_borrowed_2010 = get_financing_amount(metric_id_borrowed, year_id_2010)
    amount_loaned_2010 = get_financing_amount(metric_id_loaned, year_id_2010)

    # ------------------------------------------------------------------
    # 3. Compute the desired ratio and persist
    # ------------------------------------------------------------------
    ratio = compute_ratio(amount_borrowed_2010, amount_loaned_2010, decimals=2)

    with open(output_path, "w") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented) – compute securities borrowed / securities loaned ratio for 2010"
    )
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()
    main(args.output)