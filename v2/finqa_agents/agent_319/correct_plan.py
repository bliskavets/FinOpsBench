import argparse

from tools import get_principal_amount_by_year, calculate_ratio


def main():
    parser = argparse.ArgumentParser(description="Compute the required ratio using provided tools.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1: fetch principal amounts for the two floating-rate notes
    amount_2015 = get_principal_amount_by_year(2015)  # in millions USD
    amount_2016 = get_principal_amount_by_year(2016)  # in millions USD

    # Step 2: compute the ratio (2015 amount divided by 2016 amount)
    ratio = calculate_ratio(amount_2015, amount_2016, round_to=2)

    # Step 3: write the answer
    with open(args.output, "w", encoding="utf-8") as f:
        # ensure the ratio is formatted with exactly two decimal places
        f.write(f"{ratio:.2f}")


if __name__ == "__main__":
    main()