import argparse
from tools_augmented import (
    get_doors_for_geo_segment_by_name,
    get_segment_id,
    get_total_doors_for_segment_date,
)


def main():
    """Compute the percentage of wholesale doors located in Europe as of 2010-04-03."""
    parser = argparse.ArgumentParser(
        description="Derive answer for: 'What percentage of doors in the wholesale segment as of April 3, 2010 were in the Europe geography?'",
    )
    parser.add_argument("--output", required=True, help="Path to write plain-text answer")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1) Define the key parameters encoded in the natural-language question.
    # ---------------------------------------------------------------------
    snapshot_date = "2010-04-03"
    segment_name = "Wholesale"
    europe_geo_name = "Europe"

    # ---------------------------------------------------------------------
    # 2) Fetch the numeric facts through the augmented tools layer.
    #    We purposefully use multiple tools to demonstrate a multi-hop path.
    # ---------------------------------------------------------------------
    # 2a) Europe doors (geo+segment specific)
    europe_doors = get_doors_for_geo_segment_by_name(
        europe_geo_name, segment_name, snapshot_date
    )

    # 2b) Worldwide total doors for the same segment/date
    segment_id = get_segment_id(segment_name)  # hop: name → surrogate id
    total_doors = get_total_doors_for_segment_date(segment_id, snapshot_date)

    # ---------------------------------------------------------------------
    # 3) Compute percentage and format as requested (integer %)
    # ---------------------------------------------------------------------
    percentage = round(europe_doors / total_doors * 100)
    answer = f"{percentage}%"  # expected: "49%"

    # ---------------------------------------------------------------------
    # 4) Persist result for the evaluation harness
    # ---------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
