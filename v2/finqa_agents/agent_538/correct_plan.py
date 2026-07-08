import argparse

from tools import get_stock_value, calculate_percentage_change


QUESTION_COMPANY = "HUM"  # company ticker in DB
DATE_2011 = "12/31/2011"
DATE_2012 = "12/31/2012"


def main():
    """Compute the percent decline in HUM stock performance from 2011 to 2012.

    The logic follows exactly what a reasoning agent is expected to do using the
    provided tools:

    1. Fetch the performance value for HUM on 12/31/2011.
    2. Fetch the performance value for HUM on 12/31/2012.
    3. Calculate the percentage change using the helper tool.
    4. Round to the nearest whole percent and format the answer as a string
       terminated with the % symbol.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # Step 1 & 2: gather the two yearly values using the abstraction layer
    value_2011 = get_stock_value(QUESTION_COMPANY, DATE_2011)
    value_2012 = get_stock_value(QUESTION_COMPANY, DATE_2012)

    # Step 3: compute percent change (negative indicates a decline)
    percent_change = calculate_percentage_change(value_2011, value_2012)

    # Step 4: round and format
    answer_formatted = f"{round(percent_change)}%"  # expectation is an integer percent

    with open(args.output, "w") as f:
        f.write(answer_formatted)


if __name__ == "__main__":
    main()
