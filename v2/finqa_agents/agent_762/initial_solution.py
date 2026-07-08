import argparse, re, json, sys, math

def extract_balance(text:str, pattern:str):
    """Extract numeric balance from the table line that matches pattern."""
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Pattern not found: {pattern}")
    # remove commas and possible dollar sign
    num_str = match.group(1).replace(',', '')
    return float(num_str)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    # Raw extract from the scenario (table portion only for clarity)
    table_text = """
    balance as of january 1 2015|$ 127
    actual return on assets|12
    purchases issuances and settlements net|-3 ( 3 )
    balance as of december 31 2015|$ 136
    """

    # Patterns to locate the two balances
    start_pattern = r"balance as of january 1 2015\|\$?\s*([0-9]+(?:\.[0-9]+)?)"
    end_pattern   = r"balance as of december 31 2015\|\$?\s*([0-9]+(?:\.[0-9]+)?)"

    start_balance = extract_balance(table_text, start_pattern)
    end_balance   = extract_balance(table_text, end_pattern)

    growth_rate = (end_balance - start_balance) / start_balance * 100  # percentage

    # Round to one decimal as presented in the sample answer
    answer = f"{growth_rate:.1f}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()
