import argparse
from typing import List

# Import the *augmented* tool-layer API
from tools_augmented import (
    get_company_id_by_name,
    list_event_ids,
    get_issuance_shares,
    aggregate_shares,
)

###############################################################################
#                        Deterministic reference solution                     #
# --------------------------------------------------------------------------- #
# Multi-hop chain used by the evaluation harness                              #
#   1. Resolve Kraft-Heinz → company_id (hop 1).                               #
#   2. Year-by-year, obtain issuance-event IDs with list_event_ids  (hop 2).   #
#   3. For each year, turn those IDs into concrete share counts via            #
#      get_issuance_shares (hop 3).                                            #
#   4. Per-year totals are produced with aggregate_shares (hop 4).             #
#   5. Final grand total -> aggregate_shares again (hop 5).                    #
###############################################################################

COMPANY_NAME = "Kraft Heinz"
YEARS = [2014, 2015, 2016]


def shares_issued_for_year(company_id: int, year: int) -> int:
    """Return total shares issued by *company_id* within *year*."""
    start_date = f"{year}-01-01"
    end_date = f"{year}-12-31"

    event_ids = list_event_ids(
        company_id=company_id,
        category="issuance",
        start_date=start_date,
        end_date=end_date,
    )
    share_numbers = get_issuance_shares(event_ids)
    return aggregate_shares(share_numbers)


def compute_total_shares() -> int:
    """End-to-end deterministic calculation for the grand total."""
    company_id = get_company_id_by_name(COMPANY_NAME)
    if company_id is None:
        raise RuntimeError(f"Company '{COMPANY_NAME}' not found in DB")

    per_year_totals: List[int] = []
    for yr in YEARS:
        per_year_totals.append(shares_issued_for_year(company_id, yr))

    return aggregate_shares(per_year_totals)


def main():
    parser = argparse.ArgumentParser(
        description="Reference solution – total shares issued 2014-2016 (augmented DB)."
    )
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    answer = compute_total_shares()
    with open(args.output, "w") as fh:
        fh.write(str(answer))


if __name__ == "__main__":
    main()