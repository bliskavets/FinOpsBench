import argparse

# Import the tools created in step 3
from tools import fetch_contractual_obligation_amount, compute_percentage


def main() -> str:
    """Compute the share of long-term debt obligations in total contractual obligations for 2009."""
    target_year = 2009

    # 1. Pull the required amounts from the DB through the toolbox abstraction.
    long_term_debt = fetch_contractual_obligation_amount("long-term debt obligations", target_year)
    total_obligations = fetch_contractual_obligation_amount("total", target_year)

    # 2. Convert to percentage using the helper tool.
    answer = compute_percentage(long_term_debt, total_obligations, decimals=1)
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the contractual-obligation percentage answer and write it to a file.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written")
    args = parser.parse_args()

    result = main()
    with open(args.output, "w") as fout:
        fout.write(result)
