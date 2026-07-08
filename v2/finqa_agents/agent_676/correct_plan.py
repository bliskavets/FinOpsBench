import argparse

from tools import (
    get_trucks_and_equipment_amount_2017,
    get_net_capital_expenditure_2017,
    compute_percentage,
)


def main():
    parser = argparse.ArgumentParser(description="Execute the reference plan and write the answer")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    # --- Step-1: obtain the figures via the provided tools -------------------
    trucks_and_eq = get_trucks_and_equipment_amount_2017()
    net_capex_2017 = get_net_capital_expenditure_2017()

    # --- Step-2: perform the required computation ---------------------------
    percentage = compute_percentage(trucks_and_eq, net_capex_2017, decimals=1)

    # --- Step-3: format the result as expected ------------------------------
    answer = f"{percentage}%"  # e.g. "35.9%"

    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
