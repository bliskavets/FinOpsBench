import argparse
from tools import (
    list_home_equity_snapshot_dates,
    get_total_home_equity_portfolio,
    get_heloc_notional,
)

def calculate_percentage(total: float, part: float) -> str:
    """Return *part* as a percentage of *total*, rounded to one decimal place
    and formatted with a trailing percent sign (e.g., "72.4%")."""
    pct = round(part / total * 100, 1)
    # Avoid showing a trailing .0 (e.g., 50.0 -> "50%")
    if pct.is_integer():
        return f"{int(pct)}%"
    return f"{pct}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # 1) Discover available balance-sheet dates in the database.
    snapshot_dates = list_home_equity_snapshot_dates()

    # 2) Select the required reporting date (December 31, 2015).
    target_date = None
    for d in snapshot_dates:
        if d.startswith("2015-12-31"):
            target_date = d
            break
    if target_date is None:
        raise ValueError("Required reporting date 2015-12-31 not found in database")

    # 3) Retrieve the two numbers needed for the computation.
    total_portfolio = get_total_home_equity_portfolio(target_date)
    heloc_notional = get_heloc_notional(target_date)

    # 4) Compute the percentage and format it.
    answer = calculate_percentage(total_portfolio, heloc_notional)

    # 5) Persist the answer for the evaluation harness.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()