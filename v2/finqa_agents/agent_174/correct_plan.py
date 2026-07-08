import argparse
from tools import get_obligation_amount, get_total_aggregate_obligations


def compute_percentage_of_purchase_obligations() -> str:
    """Return the percentage of purchase obligations within total obligations."""
    # Step-1: fetch the specific obligation category amount (in millions)
    purchase_amt = get_obligation_amount("purchase_obligations")

    # Step-2: retrieve the overall total aggregate contractual obligations (in millions)
    total_amt = get_total_aggregate_obligations()

    # Step-3: calculate percentage and round to nearest whole number
    percentage = round((purchase_amt / total_amt) * 100)

    # Step-4: return in the required string format (e.g., "13%")
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser(description="Compute percentage of purchase obligations.")
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    answer = compute_percentage_of_purchase_obligations()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
