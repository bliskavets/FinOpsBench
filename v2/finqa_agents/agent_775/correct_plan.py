import argparse
from tools import get_revenue_for_category, get_total_net_revenue


def compute_equity_percentage_2013() -> str:
    """Computes the share of equity-securities revenue in total 2013 I&L revenues."""
    year = 2013
    equity_revenue = get_revenue_for_category(year, "equity securities")
    total_revenue = get_total_net_revenue(year)

    if equity_revenue is None or total_revenue in (None, 0):
        raise ValueError("Required data is missing from the database")

    percentage = (equity_revenue / total_revenue) * 100
    # Round to nearest whole number, then format with percent sign
    return f"{round(percentage)}%"


def main():
    parser = argparse.ArgumentParser(description="Generate correct answer using provided tools")
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    answer = compute_equity_percentage_2013()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()