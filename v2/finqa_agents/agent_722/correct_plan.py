import argparse
from tools import get_balance_end_of_year, compute_percentage_change


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    # Step 1: fetch the two relevant year-end balances (in millions)
    balance_2015 = get_balance_end_of_year(2015)
    balance_2016 = get_balance_end_of_year(2016)

    # Step 2: compute the year-over-year percentage change
    answer = compute_percentage_change(previous=balance_2015, current=balance_2016)

    # Persist the result so the grader can read it
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
