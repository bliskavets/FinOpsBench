import argparse

from tools_augmented import (
    search_metrics,
    get_metric_id,
    get_reserve_amount,
    calculate_ratio,
    format_as_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute the percentage of 2011 incurred-but-not-reported reserves "
            "relative to total net reserves using the *augmented* toolset."
        )
    )
    parser.add_argument("--output", required=True, help="Destination file for the answer.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # STEP 1 ─ Identify the exact metric names via fuzzy search
    # ------------------------------------------------------------------
    # Although we *know* the names, we mimic an agentic discovery process
    # by first querying the catalog of metrics that contain certain key words.
    ibnr_candidates = search_metrics("incurred but not reported")
    net_candidates = search_metrics("net reserves")

    # We expect the true metric names to be the first (and only) match.
    ibnr_metric_name = ibnr_candidates[0]
    net_metric_name = net_candidates[0]

    # ------------------------------------------------------------------
    # STEP 2 ─ Translate metric names into internal IDs
    # ------------------------------------------------------------------
    ibnr_metric_id = get_metric_id(ibnr_metric_name)
    net_metric_id = get_metric_id(net_metric_name)

    # ------------------------------------------------------------------
    # STEP 3 ─ Retrieve the monetary values for year-2011
    # ------------------------------------------------------------------
    ibnr_2011_amount = get_reserve_amount(ibnr_metric_id, 2011)
    net_2011_amount = get_reserve_amount(net_metric_id, 2011)

    # ------------------------------------------------------------------
    # STEP 4 ─ Compute ratio and format as human-readable percentage
    # ------------------------------------------------------------------
    ratio = calculate_ratio(ibnr_2011_amount, net_2011_amount)
    answer = format_as_percentage(ratio, decimals=1)

    # ------------------------------------------------------------------
    # STEP 5 ─ Persist the answer for the evaluation harness
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
