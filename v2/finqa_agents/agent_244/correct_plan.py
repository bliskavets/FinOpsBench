import argparse
from tools import (
    get_containerboard_mills_count,
    get_corrugated_manufacturing_operations_count,
    add_numbers,
)

def main():
    parser = argparse.ArgumentParser(
        description="Correct plan – compute total number of containerboard mills and corrugated manufacturing operations"
    )
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written")
    args = parser.parse_args()

    # Step 1: obtain individual counts via dedicated tools
    mills_count = get_containerboard_mills_count()
    operations_count = get_corrugated_manufacturing_operations_count()

    # Step 2: combine the partial results using the arithmetic helper tool
    total_count = add_numbers(mills_count, operations_count)

    # Step 3: write the final answer to the requested location
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(total_count))

if __name__ == "__main__":
    main()
