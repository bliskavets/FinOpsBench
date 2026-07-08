import argparse
from typing import List

# Tools exposed to the agentic layer
from tools import get_shares_issued_in_year, aggregate_shares

###############################################################################
#                               Correct Plan                                 #
###############################################################################
# Strategy (multi-hop):
#   1. For every calendar year in the scope (2014-2016) call
#      `get_shares_issued_in_year(year)` – this returns *individual* issuance
#      amounts for that year (hop 1).
#   2. Per-year we aggregate those numbers with `aggregate_shares` – this gives
#      us three yearly subtotals (hop 2).
#   3. We then aggregate the three yearly subtotals once again with
#      `aggregate_shares` to obtain the grand total across 2014-2016 (hop 3).
###############################################################################

def compute_total_shares(years: List[int]) -> int:
    """Return the cumulative number of shares issued across *years*."""
    per_year_totals: List[int] = []

    # Hop 1 & 2 – obtain year-specific lists and reduce them to subtotals.
    for y in years:
        yearly_issuances = get_shares_issued_in_year(y)
        yearly_total = aggregate_shares(yearly_issuances)
        per_year_totals.append(yearly_total)

    # Hop 3 – final aggregation across years.
    grand_total = aggregate_shares(per_year_totals)
    return grand_total


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute total shares issued from 2014-2016 using tools.")
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    years_of_interest = [2014, 2015, 2016]
    answer = compute_total_shares(years_of_interest)

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()