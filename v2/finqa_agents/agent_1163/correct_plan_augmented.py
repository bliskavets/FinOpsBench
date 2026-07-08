import argparse
from tools_augmented import (
    find_segments_by_keyword,
    get_segment_revenue,
    calculate_percentage_change,
)


def _locate_primary_asset_mgmt_segment() -> int:
    """Return the *segment_id* for the parent-level “Asset Management” segment.

    The augmented DB contains several rows whose *segment_name* contains the
    words “Asset Management” (e.g. regional sub-segments).  We first pull **all**
    such segments via ``find_segments_by_keyword`` and then pick the one whose
    name **exactly** matches "Asset Management" (case-insensitive).  That row
    holds the consolidated revenue figure required by the question.
    """
    matches = find_segments_by_keyword("Asset Management")
    for seg_id, seg_name in matches:
        if seg_name.strip().lower() == "asset management":
            return seg_id
    raise RuntimeError("Primary 'Asset Management' segment not found in DB")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Identify the segment we care about (multi-hop discovery step)
    # ------------------------------------------------------------------
    asset_mgmt_segment_id = _locate_primary_asset_mgmt_segment()

    # ------------------------------------------------------------------
    # 2) Obtain the two revenue data points via dedicated tools
    # ------------------------------------------------------------------
    rev_2008 = get_segment_revenue(asset_mgmt_segment_id, 2008)
    rev_2009 = get_segment_revenue(asset_mgmt_segment_id, 2009)

    # ------------------------------------------------------------------
    # 3) Compute the percentage change (another tool hop)
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(new_value=rev_2009, old_value=rev_2008)

    # ------------------------------------------------------------------
    # 4) Format and persist the answer (spec: one decimal place + % sign)
    # ------------------------------------------------------------------
    answer = f"{round(pct_change, 1)}%"
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
