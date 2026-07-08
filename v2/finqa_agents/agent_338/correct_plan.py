import argparse

from tools import (
    get_fiscal_year_end_date,
    get_stock_value_on,
    compute_percentage_return,
)


# ---------------------------------------------------------------------------
# Correct plan implementation (non-agentic code)
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description=(
            "Determine Global Payments' rate of return from fiscal-year-end 2002 "
            "to fiscal-year-end 2003 by using the provided abstraction tools."
        )
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written."
    )
    args = parser.parse_args()

    # Step-1: Determine the two relevant fiscal year-end dates (May-31 of each year).
    start_date = get_fiscal_year_end_date(2002)
    end_date = get_fiscal_year_end_date(2003)

    # Step-2: Retrieve the indexed total-return series values for Global Payments (ticker = 'GPN').
    start_value = get_stock_value_on(start_date, "GPN")
    end_value = get_stock_value_on(end_date, "GPN")

    # Step-3: Compute the percentage return across the two values.
    answer = compute_percentage_return(start_value, end_value)

    # Step-4: Persist result.
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
