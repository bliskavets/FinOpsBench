import argparse
from tools import list_segments_with_goodwill, get_goodwill_balance

"""
correct_plan.py
---------------
This script contains a *reference* (ground-truth) solution that demonstrates
how the provided high-level tools can be combined in multiple steps to arrive
at the correct answer for the question:

    "public is what percent of the total goodwill balance at December 31 2014?"

The logic purposefully makes use of **two hops**:
1. Discover which segments actually have a goodwill entry on the relevant
   date (via `list_segments_with_goodwill`).  This establishes that the date we
   are going to query is valid and that both the `public` and `consolidated`
   segments exist in the data set.
2. Fetch the goodwill balances for the two required segments with
   `get_goodwill_balance` and perform the percentage computation.

Finally, the percentage is rounded to one decimal place and formatted with a
trailing percent sign exactly as in the expected answer ("41.1%").
"""

DATE = "2014-12-31"  # ISO-8601 date used in the synthetic DB
TARGET_SEGMENT = "public"
TOTAL_SEGMENT = "consolidated"


def compute_public_percentage(date: str) -> str:
    """Compute what percentage the *public* segment represents of the
    *consolidated* total on the given *date*.

    Returns the value as a string with one decimal place and a percent sign,
    e.g. "41.1%".
    """
    # ------------------------------------------------------------------
    # 1) Verify that the required segments exist for the given date.
    # ------------------------------------------------------------------
    available_segments = list_segments_with_goodwill(date)
    if TARGET_SEGMENT not in available_segments:
        raise ValueError(f"Segment '{TARGET_SEGMENT}' not found for date {date}")
    if TOTAL_SEGMENT not in available_segments:
        raise ValueError(f"Segment '{TOTAL_SEGMENT}' not found for date {date}")

    # ------------------------------------------------------------------
    # 2) Retrieve balances via the high-level abstraction tools.
    # ------------------------------------------------------------------
    public_balance = get_goodwill_balance(TARGET_SEGMENT, date)
    consolidated_balance = get_goodwill_balance(TOTAL_SEGMENT, date)

    if public_balance is None or consolidated_balance is None:
        raise ValueError("Failed to retrieve required balances from the DB")

    # ------------------------------------------------------------------
    # 3) Perform the percentage calculation and format the output.
    # ------------------------------------------------------------------
    pct = round((public_balance / consolidated_balance) * 100, 1)
    return f"{pct}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer should be written")
    args = parser.parse_args()

    answer = compute_public_percentage(DATE)

    with open(args.output, "w") as fh:
        fh.write(answer)

    # For convenience when running the script directly
    print(answer)


if __name__ == "__main__":
    main()
