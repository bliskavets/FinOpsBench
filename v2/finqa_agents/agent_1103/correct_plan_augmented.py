import argparse

from tools_augmented import (
    list_business_lines_in_segment,
    get_line_metric_value,
    get_segment_metric_value,
)

SEGMENT_NAME = "Electronic Systems"
TARGET_YEAR = 2009


def compute_operating_expenses(segment: str, year: int) -> int:
    """Compute total operating expenses for the specified segment and year.

    We purposely take a multi-hop route:
      1. Retrieve every business-line code under the segment.
      2. For each line, obtain its net-sales figure for the target year.
      3. Sum those figures to reconstruct segment-level net sales.
      4. Separately fetch the segment-level operating profit for the same year.
      5. Operating expenses = Net sales – Operating profit.
    """
    # Step 1: discover all business lines
    line_codes = list_business_lines_in_segment(segment)

    # Step 2 & 3: aggregate net sales across lines
    net_sales = 0
    for code in line_codes:
        net_sales += get_line_metric_value(code, year, "net_sales")

    # Step 4: obtain operating profit (segment-level metric)
    operating_profit = get_segment_metric_value(segment, year, "operating_profit")

    # Step 5: compute expenses
    return net_sales - operating_profit


def main():
    parser = argparse.ArgumentParser(
        description="Compute total operating expenses in 2009 for Electronic Systems (augmented env)."
    )
    parser.add_argument("--output", required=True, help="File path to write the final answer.")
    args = parser.parse_args()

    expenses = compute_operating_expenses(SEGMENT_NAME, TARGET_YEAR)

    # Persist result
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(expenses))


if __name__ == "__main__":
    main()
