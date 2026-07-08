import argparse
from tools import calculate_percentage_change


SEGMENT_LARGE = "large market same store"
SEGMENT_SECONDARY = "secondary market same store"
BASE_YEAR = 2014
COMPARE_YEAR = 2015


def main(output_path: str):
    # 1. Obtain percentage change for both segments between 2014 and 2015
    pct_large = calculate_percentage_change(SEGMENT_LARGE, BASE_YEAR, COMPARE_YEAR)
    pct_secondary = calculate_percentage_change(SEGMENT_SECONDARY, BASE_YEAR, COMPARE_YEAR)

    # 2. The task asks for the "variation" between the two percentage decreases,
    #    meaning the absolute difference in percentage points.
    variation = abs(pct_large - pct_secondary)

    # 3. Format the answer with one decimal place followed by the percent sign.
    answer = f"{variation:.1f}%"

    # 4. Persist the answer so the evaluation harness can read it.
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute variation between percentage decreases for two segments.")
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()
    main(args.output)
