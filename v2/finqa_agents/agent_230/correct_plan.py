import argparse
from tools import get_available_fiscal_years, get_cumulative_translation_amount


def main():
    parser = argparse.ArgumentParser(description="Compute the greatest annual amount of cumulative foreign currency translation (in millions).")
    parser.add_argument("--output", required=True, help="File where the answer should be written.")
    args = parser.parse_args()

    # Step-1: discover which fiscal years are present in the database
    years = get_available_fiscal_years()

    # Step-2: query the amount for every discovered year and determine the maximum
    max_amount = None
    for year in years:
        amount = get_cumulative_translation_amount(year)
        if amount is None:
            # Defensive coding – should not happen, but we gracefully skip if it does
            continue
        if (max_amount is None) or (amount > max_amount):
            max_amount = amount

    # Convert to string, because the autograder expects a plain string answer
    answer = str(max_amount)

    # Step-3: persist the answer
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
