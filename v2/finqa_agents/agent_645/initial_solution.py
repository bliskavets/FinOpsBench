import argparse
import re
import sys


def extract_balances(text):
    """Extract numeric balances for 2009 and 2008 from the table inside the text.
    The table row for 'interest rate swaps' contains the needed figures.
    """
    # Locate the table row that starts with a pipe and contains 'interest rate swaps'
    pattern_row = re.compile(r"\|\s*interest rate swaps[^\n]*", re.IGNORECASE)
    match = pattern_row.search(text)
    if not match:
        raise ValueError("Could not find the 'interest rate swaps' row in the scenario text.")

    row = match.group(0)
    # Split by pipe and strip spaces
    cells = [c.strip() for c in row.strip().split('|') if c.strip()]
    # Expected cells: [contract type, balance 2009, balance 2008]
    if len(cells) < 3:
        raise ValueError("Unexpected table row format: " + row)

    # Extract numeric part from balances (remove $ commas etc.)
    def clean_num(s):
        num_match = re.search(r"([0-9,]+(?:\.[0-9]+)?)", s)
        if not num_match:
            raise ValueError(f"Could not parse numeric value from '{s}'")
        return float(num_match.group(1).replace(',', ''))

    balance_2009 = clean_num(cells[1])
    balance_2008 = clean_num(cells[2])
    return balance_2009, balance_2008


def compute_average(balances):
    return sum(balances) / len(balances)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to the output file')
    args = parser.parse_args()

    # Full scenario text including the table. In a real setting this would be provided externally.
    scenario_text = """
    the table below represents unrealized losses related to derivative amounts included in 201caccumulated other comprehensive loss 201d for the years ended december 31 , ( in thousands ) : balance in accumulated other comprehensive loss .

    ----
    Table:

    |contract type|balance in accumulated other comprehensive loss 2009|balance in accumulated other comprehensive loss 2008|
    |-|-|-|
    |interest rate swaps|$ 13053|$ 18874|
    ----
    """

    balances = extract_balances(scenario_text)
    average_balance = compute_average(balances)

    # Write the answer as a string, exactly matching the expected format
    with open(args.output, 'w') as f:
        f.write(str(average_balance))


if __name__ == '__main__':
    main()