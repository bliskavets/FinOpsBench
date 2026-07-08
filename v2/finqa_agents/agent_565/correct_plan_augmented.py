import argparse
from tools_augmented import (
    get_total_sales_for_segment,
    get_segment_region_sales,
)


def compute_na_share_2015() -> str:
    """Compute North America share (%) of Consumer Packaging sales in 2015."""
    year = 2015
    segment = "Consumer Packaging"
    region = "North America"

    total_sales_mn = get_total_sales_for_segment(segment, year)
    na_sales_mn = get_segment_region_sales(segment, region, year)

    if total_sales_mn == 0:
        raise ZeroDivisionError("Total sales are zero; cannot compute percentage.")

    pct = round((na_sales_mn / total_sales_mn) * 100)
    return f"{pct}%"


def main():
    parser = argparse.ArgumentParser(description="Correct plan using augmented tools to get the final answer")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    answer = compute_na_share_2015()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
