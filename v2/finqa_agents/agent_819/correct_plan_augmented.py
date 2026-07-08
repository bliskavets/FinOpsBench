import argparse
from tools_augmented import (
    list_all_years_with_interest_income,
    list_segments_for_year,
    get_interest_income_amount,
    sum_numbers,
)

# ---------------------------------------------------------------------------
#                          HELPERS FOR THE AUGMENTED DB
# ---------------------------------------------------------------------------

def yearly_interest_income(year: int) -> float:
    """Aggregate segment-level interest income for *year* into a single number."""
    segments = list_segments_for_year(year)
    # Retrieve interest income per segment and sum.
    segment_amounts = [get_interest_income_amount(year, seg) for seg in segments]
    return sum_numbers(segment_amounts)


def combined_interest_income(start_year: int, end_year: int) -> float:
    """Return the total interest income between *start_year* and *end_year* (inclusive)
    using only the public toolbox functions for the augmented environment."""
    available_years = list_all_years_with_interest_income()
    relevant_years = [y for y in available_years if start_year <= y <= end_year]
    # Compute yearly totals first (multi-hop) then aggregate across years.
    yearly_totals = [yearly_interest_income(y) for y in relevant_years]
    return sum_numbers(yearly_totals)


# ---------------------------------------------------------------------------
#                                   MAIN
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute combined 2011+2012 interest income using augmented tools."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    total_income = combined_interest_income(2011, 2012)

    # Write as plain string (no commas, no units)
    with open(args.output, "w") as f:
        f.write(f"{total_income}")


if __name__ == "__main__":
    main()
