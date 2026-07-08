import argparse
from tools_augmented import (
    list_discontinued_segments,
    get_segment_id_by_name,
    get_segment_net_sales,
    get_segment_operating_income,
    compute_return_on_sales,
)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Derive the operating-income return on sales (ROS) for PPG's "
            "discontinued Glass segment in 2017 by orchestrating the high-" \
            "level tools exposed in tools_augmented.py."
        )
    )
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Discover which segments are discontinued so we do not hard-
    #         code the internal segment_id. This demonstrates an extra
    #         hop (the agent could also directly look up by name).
    # ------------------------------------------------------------------
    discontinued_segments = list_discontinued_segments()  # → List[(segment_id, name)]

    # Find the Glass segment id dynamically.
    glass_segment_id = None
    for seg_id, name in discontinued_segments:
        if name.lower() == "glass":
            glass_segment_id = seg_id
            break

    # Fallback: use the name-to-id resolver if the quick scan above failed.
    if glass_segment_id is None:
        glass_segment_id = get_segment_id_by_name("Glass")

    # ------------------------------------------------------------------
    # Step-2: Pull the 2017 financial metrics for that segment.
    # ------------------------------------------------------------------
    target_year = 2017
    net_sales_2017 = get_segment_net_sales(glass_segment_id, target_year)  # 217.0
    op_income_2017 = get_segment_operating_income(glass_segment_id, target_year)  # 30.0

    # ------------------------------------------------------------------
    # Step-3: Convert raw numbers into ROS percentage.
    # ------------------------------------------------------------------
    ros_2017 = compute_return_on_sales(op_income_2017, net_sales_2017, precision=1)  # "13.8%"

    # ------------------------------------------------------------------
    # Step-4: Persist answer exactly.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(ros_2017)


if __name__ == "__main__":
    main()
