"""correct_plan.py
Compute: percentage of total revenue made up by Bayer Healthcare collaboration revenue in 2009.
Relies on helper tools defined in tools.py that expose controlled access to the synthetic_finance.db database.
The plan (executed in main):
1. Query Bayer Healthcare collaboration revenue for 2009 with get_partner_collaboration_revenue.
2. Query company-wide total revenue for 2009 with get_company_total_revenue.
3. Compute percentage = (bayer / total) * 100.
4. Round to nearest whole number, convert to string with '%' sign.
5. Write the result to --output.
"""
import argparse
from typing import Optional

from tools import (
    get_partner_collaboration_revenue,
    get_company_total_revenue,
)

def compute_percentage(partner: str, year: int) -> Optional[str]:
    """Compute partner contribution as a percentage of total revenue for a given year.

    Parameters
    ----------
    partner : str
        Collaboration partner name (case-insensitive).
    year : int
        Fiscal year.

    Returns
    -------
    Optional[str]
        Percentage formatted like "18%" or None if data is incomplete.
    """
    partner_rev = get_partner_collaboration_revenue(partner, year)
    total_rev = get_company_total_revenue(year)

    if partner_rev is None or total_rev is None:
        return None

    pct = round((partner_rev / total_rev) * 100)
    return f"{pct}%"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    answer = compute_percentage("bayer healthcare", 2009)
    if answer is None:
        raise ValueError("Insufficient data to compute the requested percentage.")

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
