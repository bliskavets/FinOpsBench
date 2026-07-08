import argparse
from pathlib import Path

# Import ONLY the higher-level abstractions from the augmented tool suite
from tools_augmented import (
    get_opening_balance,
    sum_event_amounts,
    calculate_percentage_change,
    format_percentage,
)

# ---------------------------------------------------------------------------
# Correct plan (augmented DB version)
# ---------------------------------------------------------------------------
#   Question: How much did the company’s valuation allowance decrease from 2010
#             to 2012?
#
#   Augmented-DB reasoning path:
#       1. Obtain the opening balance on 1-Jan-2010.
#       2. Calculate the *net* of all valuation-allowance events from
#          2010-01-02 through 2012-12-31 (inclusive).  This yields the overall
#          change in the allowance during the interval.
#       3. Derive the closing balance at 31-Dec-2012 by adding the net event
#          amount to the opening balance.
#       4. Compute the percentage change between the opening (step 1) and the
#          closing (step 3) balances.
#       5. Format the value with one decimal place and a trailing "%".
#
#   Tools used (in order):
#       * get_opening_balance(year)
#       * sum_event_amounts(start_date, end_date)
#       * calculate_percentage_change(start_value, end_value)
#       * format_percentage(value, decimals=1)
# ---------------------------------------------------------------------------


def main(output_path: str) -> None:
    # Step 1: opening balance on 2010-01-01
    opening_2010 = get_opening_balance(2010)

    # Step 2: net change from events between 2010-01-02 and 2012-12-31
    net_events = sum_event_amounts("2010-01-02", "2012-12-31")

    # Step 3: derived closing balance at 2012-12-31
    closing_2012 = opening_2010 + net_events

    # Step 4: compute percentage change (expected negative)
    pct_change = calculate_percentage_change(opening_2010, closing_2012)

    # Step 5: human-readable formatting (one decimal place)
    answer = format_percentage(pct_change, decimals=1)

    # Persist the answer
    Path(output_path).write_text(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the correct answer using the augmented DB tools.")
    parser.add_argument("--output", required=True, help="Where to write the resulting answer string.")
    args = parser.parse_args()

    main(args.output)
