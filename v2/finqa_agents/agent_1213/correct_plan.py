import argparse
from tools import (
    list_all_transactions,
    get_cash_consideration,
    get_total_consideration,
    compute_percentage,
)

def main():
    parser = argparse.ArgumentParser(description="Derive answer for ECP & AIS cash portion question using provided tools.")
    parser.add_argument("--output", required=True, help="Path to file where answer will be written")
    args = parser.parse_args()

    # 1. Discover available transactions (robust even if DB grows later)
    transactions = list_all_transactions()
    if not transactions:
        raise ValueError("No transactions found in the synthetic database.")

    # We know the question is about the ECP & AIS combination. Look it up defensively.
    target_name = None
    for name in transactions:
        if "ecp" in name.lower() and "ais" in name.lower():
            target_name = name
            break
    # Fallback – if only one transaction exists just take it.
    if target_name is None:
        if len(transactions) == 1:
            target_name = transactions[0]
        else:
            raise ValueError("Could not uniquely identify the ECP & AIS transaction in database.")

    # 2. Fetch the required numeric components.
    cash_thousands = get_cash_consideration(target_name)          # value is in thousands
    total_thousands = get_total_consideration(target_name)        # value is in thousands

    # 3. Compute percentage (the units cancel out, so thousands don't matter).
    answer = compute_percentage(cash_thousands, total_thousands, decimals=1)

    # 4. Persist answer
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()