import argparse


def calculate_percentage_return(start_value: float, end_value: float) -> str:
    """Calculate the cumulative percentage return from start_value to end_value.

    Args:
        start_value (float): Initial investment value (e.g., $100).
        end_value (float): Final investment value after the period.

    Returns:
        str: Percentage return formatted as a string with a trailing percent sign, e.g. "154%".
    """
    if start_value == 0:
        raise ValueError("Start value cannot be zero when calculating percentage return.")
    percentage = (end_value - start_value) / start_value * 100
    # Round to the nearest whole number as is typical for shareholder return graphs.
    return f"{round(percentage)}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the cumulative total shareholder return for Apple Inc. for the four years ended 2014.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")

    args = parser.parse_args()

    # Synthetic reconstruction of the relevant portion of the table from the scenario description.
    # Year : value (cumulative return if $100 invested in Sep 2010)
    apple_returns = {
        2010: 100,
        2011: 138,
        2012: 229,
        2013: 170,
        2014: 254,
        2015: 294,
    }

    # We need the cumulative total shareholder return for the four years ended 2014.
    # This means comparing the value at the end of 2014 (254) with the initial $100 in 2010.
    answer = calculate_percentage_return(apple_returns[2010], apple_returns[2014])

    # Write the answer to the specified output file.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()