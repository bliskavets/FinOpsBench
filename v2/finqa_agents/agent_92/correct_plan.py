import argparse

from tools import get_reported_net_income, get_basic_earnings_per_share


def compute_outstanding_shares(year: int) -> float:
    """Compute the weighted-average number of common shares outstanding (in millions)
    for a given fiscal year using the accounting identity:

        Basic EPS = Net Income / Weighted-average shares outstanding

    Therefore, Shares = Net Income / Basic EPS.
    The result is rounded to one decimal place, matching the presentation
    in the original disclosure.
    """
    net_income_mil = get_reported_net_income(year)      # millions
    basic_eps = get_basic_earnings_per_share(year)      # dollars/share

    if basic_eps == 0:
        raise ZeroDivisionError("Basic EPS is zero; cannot compute shares outstanding.")

    shares_mil = round(net_income_mil / basic_eps, 1)   # millions of shares
    return shares_mil


def main():
    parser = argparse.ArgumentParser(description="Derive the number of outstanding shares from Net Income and EPS.")
    parser.add_argument("--output", required=True, help="File path where the computed answer will be written")
    parser.add_argument("--year", type=int, default=2005, help="Fiscal year to evaluate (default: 2005)")
    args = parser.parse_args()

    shares_outstanding = compute_outstanding_shares(args.year)

    # Write the numeric answer as a plain string (e.g., "331.2")
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(str(shares_outstanding))


if __name__ == "__main__":
    main()
