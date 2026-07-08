import argparse
from tools import (
    get_non_interest_revenue,
    get_total_revenues_net_of_interest_expense,
    calculate_percentage,
)

def main():
    parser = argparse.ArgumentParser(description="Compute percentage answer using tools.")
    parser.add_argument("--output", required=True, help="File to write the final answer to.")
    args = parser.parse_args()

    # Step 1: Fetch required metrics for 2009 via provided tools
    non_interest_rev_2009 = get_non_interest_revenue(2009)
    total_rev_net_interest_2009 = get_total_revenues_net_of_interest_expense(2009)

    # Step 2: Calculate the percentage using helper tool
    answer = calculate_percentage(non_interest_rev_2009, total_rev_net_interest_2009)

    # Step 3: Persist the answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
