import argparse
from pathlib import Path

# Import the abstractions ("tools") that wrap the underlying DB.
from tools import (
    fetch_net_revenue,
    fetch_variance_amount,
    compute_difference,
    compute_percentage,
)


def solve() -> str:
    """Return the answer as a percentage string like '109%'."""

    # 1. Pull the two yearly net-revenue figures (in millions of dollars).
    rev_2006 = fetch_net_revenue(2006)
    rev_2007 = fetch_net_revenue(2007)

    # 2. Compute the net change between 2006 and 2007.
    net_change = compute_difference(rev_2007, rev_2006)  # 231.0 – 192.2 = 38.8

    # 3. Retrieve the variance attributed to fuel recovery.
    fuel_recovery_variance = fetch_variance_amount("fuel recovery")  # 42.6

    # 4. Compute what percent the fuel-recovery variance is of the total net change.
    percent_val = compute_percentage(fuel_recovery_variance, net_change)

    # 5. Round to the nearest whole number and append a percent sign.
    answer = f"{round(percent_val)}%"  # -> '109%'
    return answer


def main():
    parser = argparse.ArgumentParser(description="Compute the correct answer and write to file.")
    parser.add_argument("--output", required=True, help="Destination file path for the answer")
    args = parser.parse_args()

    result = solve()

    output_path = Path(args.output)
    output_path.write_text(result, encoding="utf-8")


if __name__ == "__main__":
    main()