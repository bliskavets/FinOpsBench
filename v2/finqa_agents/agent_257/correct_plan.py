import argparse
from pathlib import Path

# Import the helper tools that query the synthetic database
from tools import (
    get_depreciation_for_segment_year,
    sum_depreciation_for_segments,
)

def main():
    parser = argparse.ArgumentParser(description="Compute answer for benchmark question.")
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    YEAR = 2008

    # 1. Retrieve America's depreciation & amortisation for 2008
    americas_da = get_depreciation_for_segment_year("americas", YEAR)

    # 2. Retrieve the combined depreciation & amortisation for Europe and Asia Pacific for 2008.
    europe_asia_total = sum_depreciation_for_segments(["europe", "asia pacific"], YEAR)

    # 3. Compute the percentage of Americas relative to the Europe+Asia total
    percentage = americas_da / europe_asia_total * 100.0

    # 4. Format the answer with two decimals followed by a percent sign
    answer = f"{percentage:.2f}%"

    # 5. Persist the answer
    output_path = Path(args.output)
    with output_path.open("w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()