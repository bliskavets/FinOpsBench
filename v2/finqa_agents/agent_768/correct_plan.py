import argparse

# Import tools exposed for agent usage
from tools import get_basic_eps, get_weighted_avg_basic_shares


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Step-1: Retrieve the two required numerical inputs from the database via tools.
    eps_basic_2007 = get_basic_eps(2007)                # dollars per share
    shares_basic_2007 = get_weighted_avg_basic_shares(2007)  # millions of shares

    # Step-2: Compute net income.
    # Net income (in millions of dollars) = Basic EPS * Weighted-average basic shares.
    net_income_2007 = eps_basic_2007 * shares_basic_2007

    # Step-3: Format answer as a string rounded to one decimal place (per reference answer).
    answer_str = f"{net_income_2007:.1f}"

    # Step-4: Persist the answer to the required output file.
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer_str)


if __name__ == "__main__":
    main()