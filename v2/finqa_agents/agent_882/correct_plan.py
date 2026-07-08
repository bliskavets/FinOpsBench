import argparse
from tools import get_equity_securities_net_revenue, get_total_net_revenues


def compute_percentage(numerator: float, denominator: float) -> str:
    """Return rounded whole-number percentage as a string like '67%'."""
    pct = round((numerator / denominator) * 100)
    return f"{int(pct)}%"


def main():
    parser = argparse.ArgumentParser(description="Derive percentage of total net revenues attributable to equity securities for 2014.")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # 1. Fetch required numeric values via high-level tools.
    equity_2014 = get_equity_securities_net_revenue(2014)
    total_2014 = get_total_net_revenues(2014)

    # 2. Compute the requested percentage.
    answer = compute_percentage(equity_2014, total_2014)

    # 3. Persist the answer.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
