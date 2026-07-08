import argparse
from tools import (
    list_available_report_dates,
    get_total_net_notional,
    get_agriculture_related_notional,
)


def compute_ag_share(report_date: str) -> str:
    """Return the share of agricultural-related notional as a percentage string."""
    total = get_total_net_notional(report_date)
    ag = get_agriculture_related_notional(report_date)

    # Protect against division by zero (should not happen in our data set)
    if total == 0:
        raise ValueError(f"Total net notional is zero for {report_date}; cannot compute share.")

    share_pct = ag / total * 100
    # One decimal place, exactly as in the provided correct answer example (61.9%)
    return f"{share_pct:.1f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer should be written.")
    args = parser.parse_args()

    # 1) Discover what report dates exist in the database.
    dates = list_available_report_dates()
    if not dates:
        raise RuntimeError("No report dates found in the commodity_derivatives table.")

    # 2) Use the most recent date (the first one because list is ordered DESC in tools).
    latest_date = dates[0]

    # 3) Compute the agricultural share for that date.
    answer = compute_ag_share(latest_date)

    # 4) Persist the answer.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
