import argparse
from pathlib import Path

# Import the abstractions supplied for the agent
from tools import (
    get_instrument_value_on_date,
    calculate_percentage_change,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # 1. Define the constants that describe the query we need to answer.
    instrument = "amex airline index"
    start_date = "12/31/2013"
    end_date = "12/31/2014"

    # 2. Retrieve the two point-in-time values via the database abstraction tool.
    start_val = get_instrument_value_on_date(instrument, start_date)
    end_val = get_instrument_value_on_date(instrument, end_date)

    # 3. Compute the percentage growth between the two values using the helper tool.
    growth_percent = calculate_percentage_change(start_val, end_val)

    # 4. Format according to the expected answer style (e.g. "49%") and write out.
    answer = f"{growth_percent}%"

    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
