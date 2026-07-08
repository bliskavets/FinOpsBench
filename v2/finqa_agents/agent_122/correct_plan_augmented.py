import argparse
from tools_augmented import (
    get_quarterly_dividend_rates,
    get_quarterly_dividend_payments,
)


def _annual_sum_from_quarterly(records, key):
    """Utility: given list of dicts for quarters, sum the *key* across all records."""
    values = [rec[key] for rec in records if key in rec]
    if not values:
        raise ValueError("No quarterly data found to aggregate.")
    return sum(values)


def compute_issued_shares_millions(year: int) -> float:
    """Compute total shares outstanding (in millions) for *year* using dividend data.

    Steps (multi-hop reasoning mirrored for the agent):
        1. Fetch per-share dividend for each quarter.
        2. Aggregate to obtain annual per-share dividend.
        3. Fetch total cash dividend paid (USD millions) for each quarter.
        4. Aggregate to obtain annual total cash dividend (USD millions).
        5. Divide total cash by per-share dividend to recover number of shares (millions).
    """
    # Hop 1 & 2: annual per-share dividend
    quarterly_rates = get_quarterly_dividend_rates(year)
    annual_rate = _annual_sum_from_quarterly(quarterly_rates, "amount_per_share")

    if annual_rate == 0:
        raise ValueError("Annual per-share dividend cannot be zero.")

    # Hop 3 & 4: annual total cash dividend (USD millions)
    quarterly_payments = get_quarterly_dividend_payments(year)
    annual_total_millions = _annual_sum_from_quarterly(quarterly_payments, "total_amount_millions")

    # Hop 5: issued shares = total cash / per-share dividend
    shares_millions = annual_total_millions / annual_rate
    return round(shares_millions, 2)


def main():
    parser = argparse.ArgumentParser(description="Compute issued shares for 2014 using augmented tools.")
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    answer = compute_issued_shares_millions(2014)

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()