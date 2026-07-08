import argparse
from tools import fetch_maturity, calc_percentage_growth


def main():
    """Compute the growth rate of debt maturities from 2008 to 2009 using tool abstractions.

    The plan is deliberately multi-step:
        1. Fetch 2008 scheduled maturity via `fetch_maturity`.
        2. Fetch 2009 scheduled maturity via `fetch_maturity`.
        3. Pass both figures into `calc_percentage_growth` to obtain the percentage change.
        4. Write the resulting string (e.g. "214%") to the requested --output path.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path where the answer will be written")
    args = parser.parse_args()

    start_year = 2008
    end_year = 2009

    # Step 1: obtain raw figures
    start_value = fetch_maturity(start_year)
    if start_value is None:
        raise ValueError(f"No maturity data available for {start_year}")

    end_value = fetch_maturity(end_year)
    if end_value is None:
        raise ValueError(f"No maturity data available for {end_year}")

    # Step 2: compute growth rate
    answer = calc_percentage_growth(start_value, end_value)

    # Step 3: persist the answer for evaluation
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
