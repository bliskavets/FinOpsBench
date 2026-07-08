import argparse

from tools import get_base_year, get_cumulative_value, calculate_percentage_return


def main():
    """Compute the cumulative total shareholder return for Apple Inc. for the four years ended 2014.

    The logic intentionally mirrors how an analyst would proceed using the tools:
    1. Discover the earliest year in the database for Apple (serves as base year).
    2. Fetch the cumulative values for Apple for both the base year and 2014.
    3. Calculate the percentage return between those two figures.
    4. Persist the result to the path supplied via --output.
    """

    parser = argparse.ArgumentParser(description="Derive the correct answer using the provided tools.")
    parser.add_argument("--output", required=True, help="File where the computed answer will be written.")

    args = parser.parse_args()

    company = "Apple Inc."

    # Step 1: Determine the starting (base) fiscal year for Apple in our data set.
    base_year = get_base_year(company)
    if base_year is None:
        raise RuntimeError("Could not determine base year for the company. Database incomplete.")

    # The question specifically asks for the return for the four years ended 2014.
    # That implies comparing 2014 against the base year (2010 in the synthetic data).
    target_year = 2014

    # Step 2: Retrieve cumulative values for the two years of interest.
    start_value = get_cumulative_value(company, base_year)
    end_value = get_cumulative_value(company, target_year)

    if start_value is None or end_value is None:
        raise RuntimeError("Missing cumulative return data necessary to compute the answer.")

    # Step 3: Compute percentage return.
    answer = calculate_percentage_return(start_value, end_value)

    # Step 4: Output the answer so that the evaluation harness can read it.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
