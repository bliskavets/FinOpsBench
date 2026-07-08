import argparse

from tools_augmented import (
    get_entity_id,
    get_filings_for_entity_on_date,
    get_cumulative_return_from_filing,
    calculate_difference,
    format_as_percentage,
)

# ---------------------------------------------------------------------------
# Business constants for this specific question
# ---------------------------------------------------------------------------
TARGET_DATE = "12/31/2014"
UPS_NAME = "united parcel service inc ."
SP500_NAME = "standard & poor 2019s 500 index"


def _first_or_raise(seq):
    """Utility: return first element of *seq* or raise if empty."""
    try:
        return next(iter(seq))
    except StopIteration:
        raise ValueError("Provided sequence is empty – cannot proceed with computation.")


def main():
    parser = argparse.ArgumentParser(description="Compute requested percentage difference using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to the file where the final answer will be written.")
    args = parser.parse_args()

    # 1. Resolve entity IDs.
    ups_id = get_entity_id(UPS_NAME)
    sp500_id = get_entity_id(SP500_NAME)

    # 2. Obtain at least one filing that discloses cumulative return for the target date.
    ups_filings = get_filings_for_entity_on_date(ups_id, TARGET_DATE)
    sp500_filings = get_filings_for_entity_on_date(sp500_id, TARGET_DATE)

    ups_filing_id = _first_or_raise(ups_filings)
    sp500_filing_id = _first_or_raise(sp500_filings)

    # 3. Fetch the actual cumulative-return values.
    ups_return = get_cumulative_return_from_filing(ups_filing_id)
    sp500_return = get_cumulative_return_from_filing(sp500_filing_id)

    # 4. Compute the difference and format.
    diff_value = calculate_difference(ups_return, sp500_return)
    answer = format_as_percentage(diff_value)

    # 5. Persist.
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
