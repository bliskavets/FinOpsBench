import argparse

from tools_augmented import (
    find_index_id,
    get_valuation_by_index_id,
    calculate_percentage_growth,
)


def main(output_path: str):
    """Compute the percentage growth of the S&P 500 between 2007-12-31 and
    2012-12-31 using the *augmented* tool-set.

    Logical chain (multi-hop):
      1. Resolve the internal **index_id** that corresponds to the human-readable
         name "s&p 500" by calling ``find_index_id``.
      2. Fetch the cumulative-return figure for 31-Dec-2007 via
         ``get_valuation_by_index_id``.
      3. Fetch the cumulative-return figure for 31-Dec-2012 using the same
         helper.
      4. Compute the percentage change between the two valuations with
         ``calculate_percentage_growth``.
      5. Round the result to two decimal places and append a percent sign so it
         exactly matches the expected answer format.
    """

    # Step 1: translate the name to an internal numeric identifier
    sp500_id = find_index_id("s&p 500")

    # Steps 2 & 3: obtain the start and end valuations
    start_value = get_valuation_by_index_id(sp500_id, "2007-12-31")
    end_value = get_valuation_by_index_id(sp500_id, "2012-12-31")

    # Step 4: compute growth
    growth_pct = calculate_percentage_growth(start_value, end_value)

    # Step 5: format as string (two decimal places)
    answer = f"{growth_pct:.2f}%"

    # Persist to the required output location
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Solve the S&P 500 growth task using augmented tools")
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()
    main(args.output)
