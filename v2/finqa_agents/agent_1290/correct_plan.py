import argparse

from tools import get_debt_maturity_amount, get_total_debt_maturities


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1 – obtain the aggregate amount scheduled to mature after 2011
    thereafter_amount = get_debt_maturity_amount("thereafter")  # value in thousands

    # Step 2 – obtain the total of all scheduled maturities
    total_maturities = get_total_debt_maturities()  # value in thousands

    # Step 3 – compute percentage share
    percentage = thereafter_amount / total_maturities * 100
    answer = f"{percentage:.1f}%"  # format to single-decimal as in the filing

    # Step 4 – persist answer
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
