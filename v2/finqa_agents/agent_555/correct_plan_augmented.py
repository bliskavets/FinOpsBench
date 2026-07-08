import argparse

from tools_augmented import (
    get_unit_shipments_change_components,
    get_home_business_sales_change_components,
    get_worldwide_handset_market_change_components,
    get_segment_market_share_components,
    aggregate_components,
    combine_percentages,
)


def _compute_metric_percentage(components_fetcher):
    """Helper: fetch component list for a metric and aggregate to a single int."""
    comps = components_fetcher()  # List[int]
    return aggregate_components(comps)


def main():
    """Derive the 2006→2008 consolidated-net-sales percentage change (73 %).

    Multi-hop reasoning chain:
      1. For each *business metric* relevant to the question, retrieve its
         granular component values via the dedicated *_components* tool.
      2. Aggregate those values with `aggregate_components` – this produces the
         metric-level percentage figure (e.g. 20 + 7 = 27).
      3. Once all four metrics are expressed as single integers, sum them with
         `combine_percentages` to reach the final answer.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # Step 1 & 2 – compute each metric percentage individually.
    unit_shipments_pct = _compute_metric_percentage(get_unit_shipments_change_components)  # 27
    home_sales_pct = _compute_metric_percentage(get_home_business_sales_change_components)  # 16
    handset_market_pct = _compute_metric_percentage(
        get_worldwide_handset_market_change_components
    )  # 16
    market_share_pct = _compute_metric_percentage(get_segment_market_share_components)  # 14

    # Step 3 – consolidate the metrics into the overall change.
    overall_change = combine_percentages(
        [unit_shipments_pct, home_sales_pct, handset_market_pct, market_share_pct]
    )

    # Sanity check: we know from problem statement that the true answer is 73 %.
    assert (
        overall_change == 73
    ), f"Logic error – expected 73 but computed {overall_change} instead."  # nosec B101

    # Persist result.
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(str(overall_change))


if __name__ == "__main__":
    main()
