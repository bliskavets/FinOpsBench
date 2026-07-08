import argparse
from tools import (
    get_contractual_obligation_total,
    get_total_contractual_cash_obligations,
    calculate_percentage,
)

def main():
    parser = argparse.ArgumentParser(description="Compute percentage of operating leases within total contractual cash obligations.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1: Retrieve the amount related to operating leases.
    operating_leases_amount = get_contractual_obligation_total("operating leases")

    # Step 2: Retrieve the grand total of all contractual cash obligations.
    total_contractual_cash = get_total_contractual_cash_obligations()

    # Step 3: Calculate the percentage (rounded to whole number as required by the answer format).
    percentage_value = calculate_percentage(operating_leases_amount, total_contractual_cash, decimals=0)

    # Step 4: Format the answer exactly as expected (e.g., "8%").
    answer = f"{int(percentage_value)}%"

    # Persist the answer.
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
