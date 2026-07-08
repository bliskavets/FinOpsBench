import argparse
from tools import list_available_money_pool_years, get_money_pool_receivable_amount


def compute_combined_balance(start_year: int, end_year: int) -> int:
    """Compute the combined balance (in thousands) of money-pool receivables
    between *start_year* and *end_year* inclusive using the available tools.
    """
    available_years = list_available_money_pool_years()

    # Select only years within the desired window that are actually present
    target_years = [y for y in available_years if start_year <= y <= end_year]
    if not target_years:
        raise ValueError("No data available for the specified year range")

    # Retrieve and sum the balances for each year individually (multi-hop usage)
    total = 0
    for year in target_years:
        amount = get_money_pool_receivable_amount(year)
        total += amount
    return total


def main():
    parser = argparse.ArgumentParser(
        description="Compute combined balance for money-pool receivables (in thousands) using provided tools"
    )
    parser.add_argument("--output", required=True, help="Path to file where answer will be written")
    args = parser.parse_args()

    combined_balance = compute_combined_balance(2013, 2016)

    # Write the answer as a plain string
    with open(args.output, "w") as f:
        f.write(str(combined_balance))


if __name__ == "__main__":
    main()
