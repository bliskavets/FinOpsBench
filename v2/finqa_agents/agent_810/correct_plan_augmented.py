import argparse
from tools_augmented import (
    list_amortization_summaries,
    get_years_in_summary,
    get_amortized_amount_for_year,
)


def identify_historical_summary_id() -> int:
    """Return the summary_id that corresponds to the historical amortisation
    figures.  We inspect the category description returned by
    list_amortization_summaries() and pick the one that contains the word
    "historical" (case-insensitive).  Raises RuntimeError if not found.
    """
    for summary_id, category in list_amortization_summaries():  # tool call
        if "historical" in category.lower():
            return summary_id
    raise RuntimeError("Could not locate the historical amortisation summary.")


def compute_total_last_three_years() -> int:
    """Core computation requested by the question using augmented tools."""
    hist_id = identify_historical_summary_id()

    # Collect all fiscal years for this summary bucket
    years = get_years_in_summary(hist_id)  # tool call
    if len(years) < 3:
        raise RuntimeError("Less than three years of data found in summary.")

    # Pick the latest (highest) 3 years
    last_three = sorted(years, reverse=True)[:3]

    # Fetch the amount for each year and sum them
    total = 0
    for yr in last_three:
        amt = get_amortized_amount_for_year(yr)  # tool call
        total += amt
    return total


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write answer")
    args = parser.parse_args()

    answer_int = compute_total_last_three_years()
    answer_str = str(answer_int)  # still "in millions"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
