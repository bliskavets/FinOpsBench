import argparse

# Import the high-level abstractions ("tools") that sit on top of the SQLite DB.
from tools import (
    get_available_years,
    get_index_value_for_year,
    calculate_percentage_return,
)


TARGET_INDEX = "s&p financial index"


def main():
    parser = argparse.ArgumentParser(
        description="Compute the 5-year cumulative return for the S&P Financial Index using provided tools."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the final answer will be written."
    )
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1. Identify the full range of years for which we have data.
    #    Even though we *know* the table covers 2010-2015, we purposefully
    #    retrieve the years programmatically so that the logic still works
    #    if more years are inserted in the DB later on.
    # ---------------------------------------------------------------------
    years = get_available_years()

    # We define the "five-year" return exactly as described in the scenario:
    # an investment of $100 on 12/31/2010 evaluated on 12/31/2015.
    if 2010 not in years or 2015 not in years:
        raise ValueError("Database does not contain the required 2010 and 2015 data points.")

    initial_value = get_index_value_for_year(TARGET_INDEX, 2010)
    final_value = get_index_value_for_year(TARGET_INDEX, 2015)

    answer = calculate_percentage_return(initial_value, final_value)

    # Write the answer to the requested output file.
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
