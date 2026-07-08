import argparse

from tools import (
    fetch_debt_maturity_amount,
    fetch_total_debt_maturities,
    compute_percentage,
)

def main():
    parser = argparse.ArgumentParser(
        description="Derive the percentage of total maturities falling in 2019 and write it to a file."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be stored"
    )
    args = parser.parse_args()

    # 1) Obtain the 2019 bucket amount (in millions).
    amount_2019 = fetch_debt_maturity_amount("2019")

    # 2) Obtain the total scheduled maturities (in millions).
    total_maturities = fetch_total_debt_maturities()

    # 3) Convert to percentage with a single decimal place, per disclosure formatting.
    answer = compute_percentage(amount_2019, total_maturities, decimals=1)

    # 4) Persist the result so the evaluation harness can read it.
    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
