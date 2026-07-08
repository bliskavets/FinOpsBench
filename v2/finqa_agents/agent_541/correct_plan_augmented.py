import argparse
from tools_augmented import (
    list_all_segments,
    get_yearly_amount,
    compute_percentage_change,
    calculate_variation_between_percentages,
)

TARGET_LARGE_KEYWORDS = ["large", "same store"]
TARGET_SECONDARY_KEYWORDS = ["secondary", "same store"]
BASE_YEAR = 2014
COMPARE_YEAR = 2015


def _find_segment_name(keywords):
    """Return the first segment whose name contains *all* keywords (case-insensitive)."""
    for name in list_all_segments():
        low = name.lower()
        if all(k in low for k in keywords):
            return name
    raise ValueError(f"No segment found that matches keywords: {keywords}")


def _percentage_change_for_segment(segment_name: str) -> float:
    """Helper to compute % change 2014→2015 for a single segment."""
    amt_2014 = get_yearly_amount(segment_name, BASE_YEAR)
    amt_2015 = get_yearly_amount(segment_name, COMPARE_YEAR)
    return compute_percentage_change(amt_2014, amt_2015)


def main(output_path: str):
    # 1. Dynamically discover the *exact* segment names from the DB so the plan
    #    remains robust even if names vary slightly across datasets.
    large_segment = _find_segment_name(TARGET_LARGE_KEYWORDS)
    secondary_segment = _find_segment_name(TARGET_SECONDARY_KEYWORDS)

    # 2. Compute percentage changes for each segment (negative ⇒ decrease).
    pct_large = _percentage_change_for_segment(large_segment)
    pct_secondary = _percentage_change_for_segment(secondary_segment)

    # 3. Calculate the absolute variation between the two percentage figures.
    variation = calculate_variation_between_percentages(pct_large, pct_secondary)

    # 4. Format with one decimal place followed by "%" as per expected answer.
    answer = f"{variation:.1f}%"

    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute percentual variation between two segment decreases (augmented DB).")
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()
    main(args.output)