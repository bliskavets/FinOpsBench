import argparse
from typing import List

# Import the high-level helper tools that wrap access to the SQLite database.
from tools import (
    list_dividend_ids_by_record_date,
    get_dividend_per_share,
    get_dividend_aggregate_millions,
)


RECORD_DATE = "2015-12-30"  # The date given in the narrative for the dividend’s record date


def compute_shares_in_millions(dividend_ids: List[int]) -> int:
    """Given one or more *dividend_ids* that share the same record date, compute
    how many shares (in *millions*) were outstanding as of that date.  The
    formula is:

        shares = aggregate_cash (in millions) / dividend_per_share (in USD)

    The company normally rounds the number of shares to the nearest whole
    million in its public filings, so we mirror that here via `round()`.
    """

    if not dividend_ids:
        raise ValueError(f"No dividend records found for record date {RECORD_DATE}")

    # In realistic filings there is usually exactly one dividend with a given
    # record date, but we defensively iterate over *all* that match and verify
    # that they produce the same outcome.  If they do not match we raise an
    # error to avoid silently picking a wrong one.
    computed_values = set()
    for div_id in dividend_ids:
        per_share = get_dividend_per_share(div_id)            # USD/share
        aggregate_mln = get_dividend_aggregate_millions(div_id)  # USD millions
        shares_mln = aggregate_mln / per_share
        computed_values.add(round(shares_mln))

    if len(computed_values) != 1:
        raise RuntimeError(
            "Inconsistent dividend data detected for the same record date: "
            f"{computed_values}"
        )

    return computed_values.pop()


def main():
    parser = argparse.ArgumentParser(description="Compute number of stockholders of record (in millions)")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # 1) Locate all dividend records for the relevant record date.
    dividend_ids = list_dividend_ids_by_record_date(RECORD_DATE)

    # 2) Compute the share count (in millions).
    shares_mln_int = compute_shares_in_millions(dividend_ids)

    # 3) Persist the result so the test harness can pick it up.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(shares_mln_int))


if __name__ == "__main__":
    main()
