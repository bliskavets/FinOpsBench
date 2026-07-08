import argparse
from pathlib import Path

# Import ONLY the high-level abstractions provided to the agent
from tools_augmented import (
    list_all_segments,
    list_line_items,
    get_revenue_amount,
    compute_percentage,
)


TARGET_YEAR = 2013
PART_LINE_ITEM = "Debt Securities and Loans"
TOTAL_LINE_ITEM = "Total Net Revenues"


def find_segment_containing(line_item_name: str) -> str:
    """Return the name of the (first) segment that reports the given line-item."""
    for segment in list_all_segments():
        items = list_line_items(segment)
        # robust, case-insensitive matching
        if any(li.lower() == line_item_name.lower() for li in items):
            return segment
    raise ValueError(f"No segment contains line-item '{line_item_name}'.")


def compute_answer() -> str:
    """Follow a multi-hop plan to derive the required percentage."""
    # ------------------------------------------------------------------
    # 1) Identify which segment includes the target line-item (hop #1).
    # ------------------------------------------------------------------
    segment_name = find_segment_containing(PART_LINE_ITEM)

    # ------------------------------------------------------------------
    # 2) Retrieve the monetary figures for the part & the total (hops #2 & #3).
    # ------------------------------------------------------------------
    part_value = get_revenue_amount(segment_name, PART_LINE_ITEM, TARGET_YEAR)
    total_value = get_revenue_amount(segment_name, TOTAL_LINE_ITEM, TARGET_YEAR)

    # ------------------------------------------------------------------
    # 3) Compute the percentage using the dedicated math helper (hop #4).
    # ------------------------------------------------------------------
    percent = compute_percentage(part_value, total_value, decimal_places=2)

    # Round to the nearest whole percent to match expected answer format.
    return f"{round(percent)}%"


def main(output_path: Path):
    answer = compute_answer()
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan using AUGMENTED tools to solve the finance task.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()
    main(Path(args.output))
