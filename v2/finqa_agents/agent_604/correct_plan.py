import argparse

# Import the public tools defined earlier
from tools import (
    get_total_shares_repurhased_in_millions,
    get_total_cost_of_repurhased_shares_in_millions,
    compute_average_price_per_share,
)


def main():
    parser = argparse.ArgumentParser(description="Compute average share repurchase cost for Q1-2008.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step-1: Fetch the raw aggregates (both expressed in millions)
    shares_mil = get_total_shares_repurhased_in_millions(2008, "Q1")
    cost_mil = get_total_cost_of_repurhased_shares_in_millions(2008, "Q1")

    # Step-2: Compute the average price per individual share in USD
    avg_price = compute_average_price_per_share(shares_mil, cost_mil)

    # Step-3: Format as in the ground-truth (two decimal places)
    answer = f"{avg_price:.2f}"

    # Persist the result
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
