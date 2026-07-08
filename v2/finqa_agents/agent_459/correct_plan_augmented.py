import argparse
from pathlib import Path

from tools_augmented import (
    get_investment_id,
    get_year_end_investment_value,
    compute_percentage_return,
    format_as_percent,
)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute the cumulative total shareholder return on Masco common "
            "stock for the five-year period ended 2010 using the AUGMENTED "
            "toolset."
        )
    )
    parser.add_argument("--output", required=True, help="Path to save the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Resolve the internal investment identifier for Masco.
    # ------------------------------------------------------------------
    masco_investment_id = get_investment_id("Masco", base_date="2005-12-31", base_amount=100.0)

    # ------------------------------------------------------------------
    # Step-2: Retrieve the year-end dollar values for the baseline $100
    #         investment at the start (2005) and end (2010) of the period.
    # ------------------------------------------------------------------
    start_value = get_year_end_investment_value(masco_investment_id, year=2005)
    end_value = get_year_end_investment_value(masco_investment_id, year=2010)

    # ------------------------------------------------------------------
    # Step-3: Calculate the cumulative percentage return over the five years.
    # ------------------------------------------------------------------
    cumulative_return_pct = compute_percentage_return(start_value, end_value)

    # ------------------------------------------------------------------
    # Step-4: Convert the numeric return into a prettified percentage string.
    # ------------------------------------------------------------------
    answer = format_as_percent(cumulative_return_pct, precision=2)

    # ------------------------------------------------------------------
    # Step-5: Persist the result so the evaluation harness can read it.
    # ------------------------------------------------------------------
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
