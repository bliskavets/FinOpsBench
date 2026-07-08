import argparse

from tools import (
    get_total_floor_space_of_segment,
    get_overall_floor_space,
)

def main(output_path: str):
    """Compute the percentage of total floor space that belongs to the
    Aeronautics segment using only the abstractions exposed in tools.py.
    The result is written to *output_path* as a plain string such as "30%".
    """

    # 1. Retrieve the total floor space for the Aeronautics segment.
    aeronautics_total = get_total_floor_space_of_segment("aeronautics")

    # 2. Retrieve the overall (grand) total across all segments.
    grand_total = get_overall_floor_space()

    # 3. Calculate the percentage and round to the nearest whole number,
    #    matching the expected reporting convention.
    percent = aeronautics_total / grand_total * 100.0
    rounded_percent = round(percent)

    answer = f"{rounded_percent}%"  # e.g. "30%"

    # 4. Persist the answer to the designated output file.
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan for Aeronautics floor-space question.")
    parser.add_argument("--output", required=True, help="File path where the answer string will be written.")
    args = parser.parse_args()

    main(args.output)
