import argparse
from tools import list_maturity_buckets, get_maturity_amount, get_total_cash_obligations


def choose_next_12m_bucket() -> str:
    """Pick the maturity bucket that represents the next 12-month obligations.
    The debt schedule provides buckets by calendar year plus a catch-all
    "thereafter" bucket.  Because the schedule is "as of December 31, 2010",
    the amounts falling in the 2011 bucket are the ones due within the next
    12 months (i.e., before December 31, 2011).

    The function therefore selects the *earliest* numeric year that appears in
    the list returned by ``list_maturity_buckets``.
    """
    buckets = list_maturity_buckets()

    numeric_years = []
    for b in buckets:
        try:
            numeric_years.append(int(b))
        except ValueError:
            # ignore non-numeric labels such as "thereafter"
            continue

    if not numeric_years:
        raise RuntimeError("Could not identify a numeric maturity bucket.")

    earliest_year = min(numeric_years)
    return str(earliest_year)


def compute_portion_due_next_12_months() -> str:
    """Compute the percentage of total cash obligations that matures within
    the next 12 months, using the helper tools that expose the synthetic DB."""

    # 1. Identify the correct bucket representing the next 12 months
    next_12m_bucket = choose_next_12m_bucket()

    # 2. Obtain the amount due in that bucket (values are in thousands)
    amount_due_next_12m = get_maturity_amount(next_12m_bucket)
    if amount_due_next_12m is None:
        raise RuntimeError(f"No amount found for bucket {next_12m_bucket}.")

    # 3. Fetch the total cash obligations figure (also in thousands)
    total_cash_obligations = get_total_cash_obligations()

    # 4. Compute the percentage
    portion = amount_due_next_12m / total_cash_obligations * 100

    # 5. Round to one decimal place and format as a percentage string
    return f"{round(portion, 1)}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the requested ratio using the provided tools")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written")
    args = parser.parse_args()

    answer = compute_portion_due_next_12_months()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
