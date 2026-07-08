import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Data extracted from the scenario table
    # Each tuple: (shares_purchased, average_price)
    data = [
        (2_099_169, 22.28),  # October 1–31 2016
        (1_454_402, 22.79),  # November 1–30 2016
        (1_269_449, 23.93)   # December 1–31 2016
    ]

    # Compute the total cost (dollars)
    total_cost = sum(shares * price for shares, price in data)

    # Convert to millions
    total_cost_millions = total_cost / 1_000_000

    # Round to one decimal place (as presented in the correct answer)
    answer = round(total_cost_millions, 1)

    # Write result as string
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))

if __name__ == "__main__":
    main()
