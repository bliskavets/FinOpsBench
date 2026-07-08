import argparse
from tools_augmented import (
    list_share_classes_for_year,
    get_total_dividends_millions,
    list_dividend_declaration_ids,
    get_dividend_rate_id,
    get_dividend_rate_amount_usd,
)


def compute_shares_outstanding_millions(fiscal_year: int = 2012) -> float:
    """Return the number of *common* shares (in millions) that received dividends.

    The augmented DB scatters the needed information across several tables.
    The minimal, still-correct path is:

        1. Discover available share-classes for the year.
        2. Select the "common" class (question explicitly refers to common stock).
        3. Fetch the aggregate cash amount paid (already *in millions* of USD).
        4. Enumerate all dividend declarations for that share-class/year.
        5. For each declaration → resolve its rate_id → get per-share USD amount.
        6. Sum the quarterly per-share amounts to obtain the annual per-share figure.
        7. Shares = total_dividends_mn / annual_per_share_usd  → round to 1 decimal.
    """

    # Step 1 – Which share-classes had dividends declared in FY2012?
    share_classes = list_share_classes_for_year(fiscal_year)
    if "common" not in share_classes:
        raise ValueError("Unexpected: no 'common' share-class found for the year.")

    # Step 3 – aggregate dividends (millions USD) for common shares
    total_div_mn = get_total_dividends_millions(fiscal_year, "common")

    # Step 4 – obtain declaration IDs for common-stock
    decl_ids = list_dividend_declaration_ids(fiscal_year, "common")

    # Step 5/6 – resolve rate→amount and accumulate
    annual_per_share_usd = 0.0
    for decl_id in decl_ids:
        rate_id = get_dividend_rate_id(decl_id)
        amount_usd = get_dividend_rate_amount_usd(rate_id)
        annual_per_share_usd += amount_usd

    # Guard against division by zero (should never happen if data is present)
    if annual_per_share_usd == 0:
        raise ValueError("Total per-share dividend computed as 0 – inconsistent DB.")

    # Step 7 – shares outstanding (in millions)
    shares_mn = total_div_mn / annual_per_share_usd

    # The 10-K rounds to one decimal place – replicate that.
    return round(shares_mn, 1)


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute number of common-stock shares (in millions) that received dividends in 2012 using the augmented toolset."
    )
    parser.add_argument("--output", required=True, help="Destination file for the answer")
    args = parser.parse_args()

    answer_value = compute_shares_outstanding_millions(2012)

    with open(args.output, "w") as fp:
        fp.write(str(answer_value))


if __name__ == "__main__":
    main()