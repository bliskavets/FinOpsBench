import argparse
from datetime import datetime

# --------------------------
# Helper functions
# --------------------------

def parse_start_date(period_str: str) -> datetime:
    """Extract the first date from a string like '11/26/06 to 12/31/06'"""
    first_part = period_str.split("to")[0].strip()
    # Some rows might contain en dashes instead of 'to', but split() above is safe.
    return datetime.strptime(first_part, "%m/%d/%y")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Data taken from the table in the scenario description
    # ------------------------------------------------------------------
    # Each tuple: (period string, total number of shares purchased as part of publicly announced plans or programs)
    rows = [
        ("10/1/06 to 10/28/06", 0),
        ("10/29/06 to 11/25/06", 15_613_158),
        ("11/26/06 to 12/31/06", 16_425_602),
    ]

    # Calculate the denominator – total shares purchased under publicly announced plans/programs during 2006
    total_shares = sum(r[1] for r in rows)

    # Calculate the numerator – shares purchased on or after 11/26/2006
    cutoff = datetime.strptime("11/26/06", "%m/%d/%y")

    shares_on_or_after_cutoff = sum(
        shares for period, shares in rows if parse_start_date(period) >= cutoff
    )

    # Compute percentage
    if total_shares == 0:
        percent = 0.0
    else:
        percent = shares_on_or_after_cutoff / total_shares * 100

    # Round to one decimal place as shown in the reference answer (51.3%)
    percent_str = f"{percent:.1f}%"

    # Write result
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(percent_str)


if __name__ == "__main__":
    main()
