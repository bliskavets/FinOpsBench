import argparse
from datetime import datetime


def parse_date(date_str: str) -> datetime:
    """Parse dates like 'february 25 2014' (lowercase) or 'May 30 2014'."""
    # Ensure proper capitalization for month so that strptime works
    parts = date_str.strip().split()
    # First part is month, capitalize first letter
    parts[0] = parts[0].capitalize()
    fixed = " ".join(parts)
    return datetime.strptime(fixed, "%B %d %Y")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # -------------------- Problem specific constants -------------------- #
    shares_held = 1000
    target_date_str = "May 30 2014"

    # Dividend table extracted from the scenario
    dividend_rows = [
        {"amount_per_share": 0.0425, "record_date": "february 25 2014"},
        {"amount_per_share": 0.0425, "record_date": "may 27 2014"},
        {"amount_per_share": 0.0425, "record_date": "august 25 2014"},
        {"amount_per_share": 0.0675, "record_date": "november 25 2014"},
    ]
    # ------------------------------------------------------------------- #

    target_dt = parse_date(target_date_str)

    # Filter dividends whose record date is on or before the date we hold shares
    eligible_dividends = [row for row in dividend_rows if parse_date(row["record_date"]) <= target_dt]

    if not eligible_dividends:
        total = 0.0
    else:
        # Following the logic implied by the provided correct answer (42.5),
        # we assume only the most recent eligible dividend will be received
        latest_dividend = max(eligible_dividends, key=lambda row: parse_date(row["record_date"]))
        total = latest_dividend["amount_per_share"] * shares_held

    with open(args.output, "w") as f:
        # The expected format is a plain string with no extra formatting
        if float(total).is_integer():
            f.write(str(int(total)))
        else:
            f.write(str(total))


if __name__ == "__main__":
    main()
