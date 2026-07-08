import argparse
from typing import List

# Import tools created for the synthetic environment
from tools import list_available_years, get_unrealized_loss_balance


CONTRACT_TYPE = "interest rate swaps"  # derivative contract we are investigating


def compute_total_balance(contract_type: str) -> int:
    """Compute the combined balance (in thousands of USD) for all years available
    for a given derivative contract type.
    Steps:
        1. Discover which fiscal years are stored for the contract type.
        2. For each year, retrieve the unrealised loss balance using the dedicated tool.
        3. Sum the balances and return the result.
    """

    # 1. Discover relevant fiscal years
    years: List[int] = list_available_years(contract_type)
    if not years:
        raise ValueError(f"No data found for contract type: {contract_type}")

    # 2. Retrieve each year's balance and accumulate
    total_balance = 0
    for yr in years:
        balance = get_unrealized_loss_balance(contract_type, yr)
        total_balance += balance

    return total_balance


def main():
    parser = argparse.ArgumentParser(
        description="Compute the total accumulated other comprehensive loss balance for two years combined."
    )
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    total = compute_total_balance(CONTRACT_TYPE)

    # Write answer as plain string
    with open(args.output, "w") as f:
        f.write(str(total))


if __name__ == "__main__":
    main()