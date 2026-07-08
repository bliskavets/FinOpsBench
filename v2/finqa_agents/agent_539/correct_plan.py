import argparse
from tools import get_reserve_amount, calculate_percentage

def main():
    parser = argparse.ArgumentParser(description="Compute the requested percentage for the 2011 year.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    # Step-1: obtain 2011 incurred-but-not-reported (IBNR) reserve figure
    ibnr_2011 = get_reserve_amount("incurred but not reported reserves", 2011)

    # Step-2: obtain 2011 total (net) reserve figure
    total_net_2011 = get_reserve_amount("net reserves", 2011)

    # Step-3: compute IBNR as a percentage of total net reserves – one decimal place
    answer = calculate_percentage(ibnr_2011, total_net_2011, decimals=1)

    # Step-4: persist the answer so that the evaluation harness can pick it up
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)

if __name__ == "__main__":
    main()
