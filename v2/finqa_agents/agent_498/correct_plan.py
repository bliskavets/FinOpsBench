import argparse

# Import the tools that were defined in tools.py
from tools import get_net_sales, diff, percent


def compute_net_sales_percent_change(start_year: int, end_year: int) -> str:
    """Compute formatted percent change in net sales from start_year -> end_year.

    The calculation is intentionally performed step-by-step using the lower-level
    tools (instead of the convenience wrapper) so that the execution path is
    clearly visible and stays aligned with the intended multi-hop reasoning
    structure of the environment.
    """
    # 1) Pull the two net-sales figures from the database via the dedicated tool
    old_val = get_net_sales(start_year)  # value for 2012
    new_val = get_net_sales(end_year)    # value for 2013

    # 2) Work out the absolute change (could be positive or negative)
    absolute_change = diff(new_val, old_val)

    # 3) Convert the absolute change into a percentage of the baseline year
    pct_change = percent(absolute_change, old_val)

    # 4) Format to a single decimal place as done in the original report
    return f"{pct_change:.1f}%"


def main(output_path: str):
    answer = compute_net_sales_percent_change(2012, 2013)
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Derive the percent change in net sales from 2012 to 2013")
    parser.add_argument("--output", required=True, help="File path where the answer string will be written")
    args = parser.parse_args()

    main(args.output)