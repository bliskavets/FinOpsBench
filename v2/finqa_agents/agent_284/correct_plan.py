import argparse
from tools import get_fair_value_per_share, calculate_percentage_change

def main():
    parser = argparse.ArgumentParser(description="Compute the percentage change in fair value per share between 2012 and 2013 using provided tools.")
    parser.add_argument("--output", required=True, help="File path to write the final answer.")
    args = parser.parse_args()

    # Step 1 – retrieve the two fair-value numbers via the database abstraction tools.
    value_2012 = get_fair_value_per_share(2012)
    value_2013 = get_fair_value_per_share(2013)

    # Step 2 – compute the percentage change (2012 ➜ 2013).
    answer = calculate_percentage_change(value_2012, value_2013)

    # Step 3 – persist the answer for evaluation.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
