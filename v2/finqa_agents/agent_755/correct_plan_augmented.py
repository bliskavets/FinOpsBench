import argparse
from typing import List

# Import augmented toolset
from tools_augmented import (
    filter_years_in_range,
    get_batch_ids,
    get_batch_shares,
    add_integers,
)

# -----------------------------------------------------------------------------
# Helper functions implementing the multi-hop reasoning chain an ideal agent
# would follow inside the augmented environment.
# -----------------------------------------------------------------------------

def shares_for_single_year(year: int) -> int:
    """Return the *total* restricted-stock shares granted in a given year."""
    # 1. Obtain IDs of *all* restricted-stock batches for that fiscal year.
    batch_ids: List[int] = get_batch_ids(year, "restricted_stock")

    # 2. Retrieve the numeric shares_granted value for each batch.
    per_batch_shares: List[int] = [get_batch_shares(bid) for bid in batch_ids]

    # 3. Sum the batch figures via the provided arithmetic helper.
    return add_integers(per_batch_shares)


def compute_three_year_total(start_year: int, end_year: int) -> int:
    """Aggregate restricted-stock grants across the inclusive year interval."""
    # Discover which fiscal years fall inside the requested interval *and* exist
    # in the database (this shields us from missing / extra noisy years).
    relevant_years: List[int] = filter_years_in_range(start_year, end_year)

    # Compute per-year totals and then one grand total.
    yearly_totals: List[int] = [shares_for_single_year(y) for y in relevant_years]
    return add_integers(yearly_totals)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # The question targets the 2011–2013 period (inclusive).
    answer_int: int = compute_three_year_total(2011, 2013)

    # Persist answer as plain string.
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(str(answer_int))


if __name__ == "__main__":
    main()
