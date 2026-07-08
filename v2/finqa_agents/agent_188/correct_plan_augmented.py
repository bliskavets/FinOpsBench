import argparse

from tools_augmented import (
    compute_total_revenue,
    calculate_percentage_change,
    format_as_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute % change in total revenue from 2009 to 2010 using augmented tools"
    )
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # Hop 1 – reconstruct consolidated revenue for each year from segment-level data
    rev_2010 = compute_total_revenue(2010)
    rev_2009 = compute_total_revenue(2009)

    # Hop 2 – compute the percentage change between the two totals
    pct_change = calculate_percentage_change(rev_2010, rev_2009)

    # Hop 3 – produce human-readable percentage string
    answer = format_as_percentage(pct_change)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
