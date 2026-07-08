import argparse
from tools import get_doors_by_location, get_total_doors, calculate_percentage


def main():
    """Derive the answer using only the public tools.

    Steps performed:
    1. Retrieve the number of doors for Europe using `get_doors_by_location`.
    2. Retrieve the overall total doors using `get_total_doors`.
    3. Compute the (rounded) percentage with `calculate_percentage`.
    4. Format the percentage as a string with a trailing percent sign and
       save it into the file specified by `--output`.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # 1. Get Europe-specific count
    europe_doors = get_doors_by_location("europe")

    # 2. Get the total count
    total_doors = get_total_doors()

    # 3. Compute percentage (rounded) that Europe represents of the total
    percentage_value = calculate_percentage(europe_doors, total_doors)

    # 4. Format as a human-readable percentage string
    answer = f"{percentage_value}%"  # e.g., "39%"

    # Persist the answer so the evaluation harness can read it
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
