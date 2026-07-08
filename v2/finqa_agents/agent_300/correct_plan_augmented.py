import argparse
from tools_augmented import (
    list_maturity_buckets,
    get_obligation_amount,
    get_summary_total,
)


def _pick_next_12m_bucket() -> str:
    """Identify the maturity bucket that corresponds to cash coming due
    within the next 12 months.

    Because the schedule is *as of December 31, 2010*, obligations maturing in
    calendar year 2011 are the ones due in the forthcoming 12-month window.  We
    therefore pick the *earliest numeric* bucket label that exists in the
    schedule returned by ``list_maturity_buckets``.
    """
    numeric_years = []
    for label in list_maturity_buckets():
        try:
            numeric_years.append(int(label))
        except ValueError:
            # ignore non-numeric labels such as "thereafter"
            continue
    if not numeric_years:
        raise RuntimeError("No numeric maturity buckets found in the schedule.")
    earliest_year = min(numeric_years)
    return str(earliest_year)


def compute_portion_due_next_12m() -> str:
    """Return the percentage of principal cash obligations that is scheduled
    to mature within the next 12 months (formatted like "1.3%" )."""

    # 1) Determine the proper bucket.
    next_12m_bucket = _pick_next_12m_bucket()

    # 2) Fetch the *principal* amount for that bucket (values are thousands).
    amount_next_12m = get_obligation_amount(next_12m_bucket, "principal")
    if amount_next_12m is None:
        raise RuntimeError(
            f"Could not find principal amount for bucket '{next_12m_bucket}'."
        )

    # 3) Obtain the total principal obligations for all buckets.
    total_obligations = get_summary_total("principal")
    if total_obligations is None:
        raise RuntimeError("Total principal obligations missing from summary.")

    # 4) Compute the proportion and format.
    portion_pct = amount_next_12m / total_obligations * 100
    return f"{round(portion_pct, 1)}%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute the requested ratio using augmented tools"
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the answer will be written",
    )
    args = parser.parse_args()

    answer = compute_portion_due_next_12m()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()