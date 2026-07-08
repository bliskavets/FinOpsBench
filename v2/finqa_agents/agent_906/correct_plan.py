import argparse
from tools import fetch_maturity_amount, compute_percentage

def main():
    """Compute: (amount due in 2011) / (total maturities) as a percentage."""

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # 1. Obtain the specific maturity amount for the year 2011.
    amount_2011 = fetch_maturity_amount("2011")

    # 2. Obtain the aggregate amount of total maturities.
    total_maturities = fetch_maturity_amount("total maturities")

    # 3. Calculate what percentage 2011 represents of the total.
    answer = compute_percentage(amount_2011, total_maturities)

    # 4. Persist the answer.
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()