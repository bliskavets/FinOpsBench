import argparse

from tools import get_allocation_amount

def main():
    parser = argparse.ArgumentParser(description="Compute the percentage of the purchase price allocated to goodwill using helper tools.")
    parser.add_argument("--output", required=True, help="File to write the final answer to.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: retrieve raw numbers via the high-level database tools
    # ------------------------------------------------------------------
    goodwill_amount = get_allocation_amount("goodwill")
    total_purchase_price = get_allocation_amount("estimated purchase price")

    # ------------------------------------------------------------------
    # Step-2: calculate the share of goodwill in percentage terms
    # ------------------------------------------------------------------
    percentage = (goodwill_amount / total_purchase_price) * 100

    # ------------------------------------------------------------------
    # Step-3: present the answer to one decimal place followed by a percent sign
    # ------------------------------------------------------------------
    answer = f"{percentage:.1f}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
