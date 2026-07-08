import argparse
from pathlib import Path

# Import the public tools that the agent will also have access to
from tools import (
    get_index_cumulative_value,
    compute_percentage_change,
)


INDEX_NAME = "s&p 500 index"
START_DATE = "2010-10-31"  # investment date
END_DATE = "2011-10-30"    # liquidation date (one year later)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # Step 1 – fetch the cumulative index values for the two dates
    start_val = get_index_cumulative_value(INDEX_NAME, START_DATE)
    end_val = get_index_cumulative_value(INDEX_NAME, END_DATE)

    # Step 2 – compute the one-year percentage return
    pct_return = compute_percentage_change(start_val, end_val)

    # Step 3 – format the answer with one decimal place followed by the percent sign
    answer = f"{pct_return:.1f}%"

    # Step 4 – persist the answer
    output_path = Path(args.output)
    output_path.write_text(answer)


if __name__ == "__main__":
    main()
