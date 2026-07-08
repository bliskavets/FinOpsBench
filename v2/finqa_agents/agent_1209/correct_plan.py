import argparse
from tools import fetch_receipt_amount, compute_percentage

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # 1) Gather the amount expected to be collected in the next 12 months (labelled "2007")
    amount_2007 = fetch_receipt_amount("2007")

    # 2) Gather the grand total of future minimum rental receipts
    total_amount = fetch_receipt_amount("total")

    # 3) Convert the two raw numbers into the requested percentage string
    answer = compute_percentage(amount_2007, total_amount, decimal_places=1)

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()