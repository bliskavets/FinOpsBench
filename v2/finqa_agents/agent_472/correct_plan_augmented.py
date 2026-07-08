import argparse

from tools_augmented import (
    list_active_segments,
    get_owned_facilities_count_for_segment,
    get_total_facilities_count_for_segment,
)


def compute_percentage_owned() -> str:
    """High-level routine that follows a multi-hop path over the exposed tools.

    Steps (all via the public tool surface):
        1. Discover which segments are *active* using `list_active_segments()`
        2. For each active segment fetch:
            a) how many facilities are owned            – `get_owned_facilities_count_for_segment()`
            b) how many facilities exist in total       – `get_total_facilities_count_for_segment()`
        3. Aggregate the two figures across segments.
        4. Compute the company-wide percentage of facilities that are owned.
        5. Format the result to two decimal places followed by a percent sign.
    """
    # ------------------------------------------------------------------
    # 1) Discover active segments (first hop)
    # ------------------------------------------------------------------
    active_segments = list_active_segments()
    if not active_segments:
        raise RuntimeError("No active segments returned – cannot proceed.")

    # ------------------------------------------------------------------
    # 2) Retrieve per-segment metrics (second & third hops)
    # ------------------------------------------------------------------
    owned_total = 0
    facilities_total = 0

    for seg in active_segments:
        owned_count = get_owned_facilities_count_for_segment(seg)
        total_count = get_total_facilities_count_for_segment(seg)

        owned_total += owned_count
        facilities_total += total_count

    # Basic sanity check
    if facilities_total == 0:
        raise ZeroDivisionError("Total facilities count is zero – cannot compute percentage.")

    # ------------------------------------------------------------------
    # 3) Compute and format the KPI
    # ------------------------------------------------------------------
    percent_owned = owned_total / facilities_total * 100
    return f"{percent_owned:.2f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the percentage of facilities that are owned by the company (augmented environment).")
    parser.add_argument("--output", required=True, help="File where the final answer should be written.")
    args = parser.parse_args()

    answer = compute_percentage_owned()

    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
