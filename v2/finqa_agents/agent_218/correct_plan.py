import argparse
from tools import get_benchmark_price, calculate_percentage_change

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    args = parser.parse_args()

    # Step 1: Fetch the starting and ending WTI benchmark prices
    start_year = 2010
    end_year = 2012
    benchmark_name = "wti crude oil"

    start_price = get_benchmark_price(benchmark_name, start_year)
    end_price = get_benchmark_price(benchmark_name, end_year)

    # Step 2: Compute the percentage change using the dedicated helper
    pct_change = calculate_percentage_change(start_price, end_price)

    # Step 3: Format the result to one decimal place followed by a percent sign
    answer = f"{pct_change:.1f}%"

    # Persist the answer so the autograder can read it
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
