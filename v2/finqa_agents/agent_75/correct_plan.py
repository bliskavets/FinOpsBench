import argparse
from datetime import datetime

from tools import get_dividends_on_or_before, calculate_total_dividend


TARGET_DATE_STR = "May 30 2014"
SHARES_HELD = 1000


def _parse_date(date_str: str) -> datetime:
    """Utility for comparing dates in YYYY–MM–DD fashion."""
    parts = date_str.strip().split()
    parts[0] = parts[0].capitalize()
    fixed = " ".join(parts)
    return datetime.strptime(fixed, "%B %d %Y")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # 1. Retrieve all dividends whose *record date* is on/before the target date.
    eligible_dividends = get_dividends_on_or_before(TARGET_DATE_STR)

    # 2. Pick the most recent (latest) one – that is the dividend you would earn
    #    for holding shares on the target date.
    if not eligible_dividends:
        total_amount = 0.0
    else:
        latest_dividend = max(eligible_dividends, key=lambda row: _parse_date(row["record_date"]))
        amount_per_share = latest_dividend["amount_per_share"]

        # 3. Compute the total cash received for the number of shares held.
        total_amount = calculate_total_dividend(amount_per_share, SHARES_HELD)

    # 4. Write the answer as a plain string.
    with open(args.output, "w") as f:
        if float(total_amount).is_integer():
            f.write(str(int(total_amount)))
        else:
            f.write(str(total_amount))


if __name__ == "__main__":
    main()
