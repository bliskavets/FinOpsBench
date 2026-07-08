import argparse
from tools import get_loan_amount, compute_percentage


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the file where the answer should be written")
    args = parser.parse_args()

    YEAR = 2016

    # Step 1: Obtain the relevant 2016 figures via the provided tools
    commercial_real_estate_loans = get_loan_amount("loans backed by commercial real estate", YEAR)
    total_loans_gross = get_loan_amount("total loans receivable gross", YEAR)

    # Step 2: Calculate the percentage with the helper tool
    percentage_whole = compute_percentage(commercial_real_estate_loans, total_loans_gross, rounding="round")

    # Step 3: Format the final answer
    answer = f"{int(percentage_whole)}%"

    # Persist the result so the evaluation script can read it
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()