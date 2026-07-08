import argparse
import math

# Import the high-level finance tools that wrap the SQLite database
from tools import (
    get_total_consumer_packaging_sales,
    get_regional_consumer_packaging_net_sales,
)


def compute_percentage(part: float, whole: float) -> int:
    """Return the percentage (rounded to nearest whole) of part / whole * 100."""
    if whole == 0:
        raise ValueError("Whole cannot be zero while computing percentage")
    return int(round((part / whole) * 100))


def main():
    parser = argparse.ArgumentParser(description="Correct plan that uses tools to answer the question")
    parser.add_argument("--output", required=True, help="Path to file where the final answer will be written")
    args = parser.parse_args()

    # Step 1: Retrieve underlying numeric facts via provided tools
    total_sales_2014_million = get_total_consumer_packaging_sales(2014)  # e.g. 3403.0
    na_sales_2014_million = get_regional_consumer_packaging_net_sales("North America", 2014)  # e.g. 2000.0

    # Step 2: Compute the requested metric – percentage of NA over total
    percentage = compute_percentage(na_sales_2014_million, total_sales_2014_million)

    # Step 3: Format answer exactly as expected (e.g., "59%")
    answer = f"{percentage}%"

    # Persist answer for evaluation
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
