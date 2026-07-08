import argparse
from tools_augmented import (
    lookup_company_id,
    fetch_dividend_total_billion,
    fetch_dividend_per_share_usd,
    convert_billions_to_dollars,
    convert_to_millions,
)

# ---------------------------------------------------------------------------
# Core deterministic solution for the **augmented** environment
# ---------------------------------------------------------------------------

def calculate_outstanding_dividend_shares(company_name: str, fiscal_year: int) -> float:
    """Return the number of shares (in *millions*) that received dividends.

    This routine follows the canonical financial relationship:

        outstanding_shares = total_dividends_dollars / dividend_per_share

    The two dividend figures live in distinct tables of the augmented DB, so
    they must be retrieved via separate tool calls.
    """

    # 1) Resolve the company surrogate key (tools operate on internal IDs)
    company_id = lookup_company_id(company_name)
    if company_id is None:
        raise ValueError(f"Company '{company_name}' not found in database")

    # 2) Pull the *aggregate* dividends declared for the year (in **billions**)
    total_dividends_bil = fetch_dividend_total_billion(company_id, fiscal_year)

    # 3) Pull the *per-share* cash dividend figure (USD per share)
    dividend_per_share_usd = fetch_dividend_per_share_usd(company_id, fiscal_year)

    # 4) Convert the aggregate figure from billions ➜ dollars
    total_dividends_usd = convert_billions_to_dollars(total_dividends_bil)

    # 5) Derive the raw share count (absolute number of shares, not millions)
    raw_share_count = total_dividends_usd / dividend_per_share_usd

    # 6) Express the result in *millions* of shares
    shares_in_millions = convert_to_millions(raw_share_count)

    return shares_in_millions


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Destination path for the answer text file")
    args = parser.parse_args()

    # We are asked specifically about ACME's 2016 dividends
    result = calculate_outstanding_dividend_shares("ACME", 2016)

    # Match the formatting of the reference answer – one decimal place
    answer_str = str(round(result, 1))

    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
