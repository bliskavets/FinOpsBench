import argparse
from tools import get_sum_after_year, get_total_debt_maturities, calculate_percentage

def main():
    parser = argparse.ArgumentParser(description="Compute percentage of debt maturing after 2019")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # Step 1: Fetch denominator – the grand-total of scheduled maturities
    total_maturities = get_total_debt_maturities()
    if total_maturities is None:
        raise ValueError("Total maturities row missing from database")

    # Step 2: Fetch numerator – sum of amounts that come due strictly after 2019
    after_2019_sum = get_sum_after_year(2019)

    # Step 3: Convert to a rounded percentage string (e.g., "69%")
    answer = calculate_percentage(after_2019_sum, total_maturities)

    # Step 4: Persist the answer
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()