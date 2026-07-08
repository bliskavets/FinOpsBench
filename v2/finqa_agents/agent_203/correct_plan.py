import argparse

from tools import (
    get_operating_lease_commitment,
    get_capital_lease_commitment,
    get_total_operating_future_lease_commitments,
    get_total_capital_future_lease_commitments,
)


def main():
    parser = argparse.ArgumentParser(description="Compute the desired percentage answer using domain tools.")
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    # 1. Retrieve 2021 commitments
    oper_2021 = get_operating_lease_commitment("fiscal 2021")
    cap_2021 = get_capital_lease_commitment("fiscal 2021")
    amount_2021 = oper_2021 + cap_2021

    # 2. Retrieve grand-total future commitments
    total_oper = get_total_operating_future_lease_commitments()
    total_cap = get_total_capital_future_lease_commitments()
    total_amount = total_oper + total_cap

    # 3. Compute percentage
    if total_amount == 0:
        percent = 0.0
    else:
        percent = (amount_2021 / total_amount) * 100.0

    answer = f"{percent:.1f}%"  # format to one decimal place like the disclosure

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()