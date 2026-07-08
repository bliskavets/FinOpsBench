import argparse
import re

def parse_balance(balance_str: str) -> int:
    """Convert balance string like "$ 13053" to integer 13053."""
    # remove dollar sign, commas, spaces
    cleaned = balance_str.replace("$", "").replace(",", "").strip()
    # Ensure we have only digits and possible parenthesis for negative (not present here)
    # If parentheses indicate negative value
    negative = False
    if cleaned.startswith('(') and cleaned.endswith(')'):
        negative = True
        cleaned = cleaned[1:-1]
    value = int(cleaned)
    return -value if negative else value


def compute_net_change(table_text: str, contract_type: str = "interest rate swaps") -> int:
    """Extract 2009 and 2008 balances for the given contract type and return net change 2009-2008."""
    # Split lines, find the row that begins with the contract type (case-insensitive)
    lines = [line.strip() for line in table_text.strip().split("\n") if line.strip()]
    target_row = None
    for line in lines:
        # remove leading | and trailing |
        if line.lower().startswith(f"|{contract_type}".lower()):
            target_row = line
            break
    if target_row is None:
        raise ValueError(f"Contract type '{contract_type}' not found in table.")
    # Split the row by |, ignore empty first item
    parts = [part.strip() for part in target_row.split("|") if part.strip()]
    # Expected parts: contract type, 2009 balance, 2008 balance
    if len(parts) < 3:
        raise ValueError("Unexpected table row format.")
    balance_2009_str = parts[1]
    balance_2008_str = parts[2]
    balance_2009 = parse_balance(balance_2009_str)
    balance_2008 = parse_balance(balance_2008_str)
    return balance_2009 - balance_2008


def main():
    parser = argparse.ArgumentParser(description="Compute net change in AOCI balance from 2008 to 2009.")
    parser.add_argument("--output", required=True, help="Path to output file to write the answer.")
    args = parser.parse_args()

    # Table extracted from scenario description
    table_text = """
|contract type|balance in accumulated other comprehensive loss 2009|balance in accumulated other comprehensive loss 2008|
|-|-|-|
|interest rate swaps|$ 13053|$ 18874|
    """

    net_change = compute_net_change(table_text)

    # Write answer as string
    with open(args.output, "w") as f:
        f.write(str(net_change))

if __name__ == "__main__":
    main()