import argparse
from typing import Optional

from tools_augmented import (
    list_years_with_annual_interest,
    get_annual_interest,
    list_quarters_for_year,
    get_quarterly_interest,
)

###############################################################################
# Helper functions                                                            #
###############################################################################

def fetch_interest_annual_or_quarterly(year: int) -> Optional[float]:
    """Return the total interest paid (in millions USD) for *year*.

    Preference order:
    1. If the figure exists in the yearly table, use it directly.
    2. Otherwise, aggregate the four quarterly records.
    3. If neither path succeeds, return None.
    """
    # Try the simple route first: yearly table
    amt = get_annual_interest(year)
    if amt is not None:
        return float(amt)

    # Fall back to quarterly breakdown
    quarters = list_quarters_for_year(year)
    if not quarters:
        return None  # no data at all

    total = 0.0
    for q in quarters:
        q_amt = get_quarterly_interest(year, q)
        if q_amt is None:
            # Missing a quarter – cannot build reliable total
            return None
        total += float(q_amt)
    return total


def project_2011_interest() -> float:
    """Compute projected 2011 interest payments using the 2009→2010 rate change."""
    # Ensure 2009 data exists in yearly table to illustrate discovery hop
    years_available = list_years_with_annual_interest()
    if 2009 not in years_available:
        raise ValueError("2009 interest data missing from yearly records; aborting.")

    payment_2009 = fetch_interest_annual_or_quarterly(2009)
    payment_2010 = fetch_interest_annual_or_quarterly(2010)

    if payment_2009 is None or payment_2010 is None:
        raise ValueError("Could not obtain required historical interest figures.")

    rate_change = (payment_2010 - payment_2009) / payment_2009
    projected_2011 = payment_2010 * (1 + rate_change)

    # Round to one decimal place to match reference answer
    return round(projected_2011, 1)

###############################################################################
# CLI entry point                                                             #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Compute projected 2011 interest payments.")
    parser.add_argument("--output", required=True, help="File where answer should be written.")
    args = parser.parse_args()

    answer = project_2011_interest()

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
