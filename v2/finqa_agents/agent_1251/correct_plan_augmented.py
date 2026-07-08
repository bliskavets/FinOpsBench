import argparse

from tools_augmented import (
    list_property_categories,
    list_metric_names,
    get_latest_metric_value,
    compute_ratio,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute ratio of call-center vs switching-center square footage (augmented)"
    )
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Discover that the relevant categories exist in the database
    # ------------------------------------------------------------------
    categories = [c.lower() for c in list_property_categories()]
    if "call center" not in categories or "switching centers" not in categories:
        raise RuntimeError("Required property categories are missing in DB")

    # ------------------------------------------------------------------
    # 2) Make sure that the metric we are interested in (size_sqft) is
    #    actually tracked for both categories.
    # ------------------------------------------------------------------
    for cat in ("call center", "switching centers"):
        metric_names = [m.lower() for m in list_metric_names(cat)]
        if "size_sqft" not in metric_names:
            raise RuntimeError(f"size_sqft metric missing for category {cat}")

    # ------------------------------------------------------------------
    # 3) Fetch *latest* square-footage numbers (the latest year happens to be
    #    2016 for both categories in our synthetic DB).  We purposely use the
    #    helper that returns a dict so that the agent (or here, the scripted
    #    plan) must extract the numeric value.
    # ------------------------------------------------------------------
    call_sqft_info = get_latest_metric_value("call center", "size_sqft")
    switch_sqft_info = get_latest_metric_value("switching centers", "size_sqft")

    call_sqft = call_sqft_info["value"]
    switch_sqft = switch_sqft_info["value"]

    # ------------------------------------------------------------------
    # 4) Compute the desired ratio using the dedicated numerical helper.
    # ------------------------------------------------------------------
    ratio = compute_ratio(call_sqft, switch_sqft)

    # ------------------------------------------------------------------
    # 5) Persist the answer with the required formatting (two decimals)
    # ------------------------------------------------------------------
    answer = f"{ratio:.2f}"
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()