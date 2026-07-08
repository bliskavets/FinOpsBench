import argparse
from tools import (
    fetch_fair_value_by_date,
    fetch_allocated_amount_by_date_and_description,
    calculate_percentage,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # Step-1: Retrieve the total fair value for the July 1 2011 valuation
    valuation_date = "2011-07-01"
    total_fair_value = fetch_fair_value_by_date(valuation_date)

    # Step-2: Retrieve the portion that relates specifically to post-merger services
    post_merger_amount = fetch_allocated_amount_by_date_and_description(
        valuation_date, "Post-merger services"
    )

    # Step-3: Convert the relationship between the two numbers into a percentage string
    percentage_str = calculate_percentage(post_merger_amount, total_fair_value, precision=1)

    # Step-4: Persist the result for the evaluator
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(percentage_str)


if __name__ == "__main__":
    main()
