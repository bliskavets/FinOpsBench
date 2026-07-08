import argparse
from tools import (
    get_reinsurance_receivables_for_year,
    calculate_ratio,
)

def main():
    parser = argparse.ArgumentParser(description="Compute ratio of reinsurance & premium receivables 2014/2013 using tools.")
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Step 1: Fetch values for each year via provided tool abstractions
    receivables_2014 = get_reinsurance_receivables_for_year(2014)
    receivables_2013 = get_reinsurance_receivables_for_year(2013)

    # Step 2: Calculate the ratio using the dedicated ratio helper
    ratio = calculate_ratio(receivables_2014, receivables_2013)

    # Step 3: Persist the result as a string
    with open(args.output, "w") as f:
        f.write(str(ratio))

if __name__ == "__main__":
    main()
