import argparse, re, sys, statistics, math

def extract_numbers_from_balance(table_markdown: str):
    """Parse the markdown table and return the list of integers for the row
    labelled "balance as of december 31" (2012, 2011, 2010)."""
    balance_line = None
    for line in table_markdown.splitlines():
        # Strip surrounding whitespace
        stripped = line.strip()
        if stripped.lower().startswith('|balance as of december 31'):
            balance_line = stripped
            break
    if balance_line is None:
        raise ValueError("Could not find the 'balance as of december 31' line in the table.")

    # balance_line example: |balance as of december 31|$ 20406|$ 24412|$ 22505|
    # Split by '|' and ignore empty first/last due to leading/trailing '|'
    cells = [cell.strip() for cell in balance_line.strip('|').split('|')]
    # First cell is the label, rest are the numbers
    number_strings = cells[1:]

    numbers = []
    for s in number_strings:
        # Remove anything that is not digit or minus sign (handle negatives though not expected here)
        num = re.sub(r'[^0-9\-]', '', s)
        if num == '' or num == '-':
            continue
        numbers.append(int(num))
    if len(numbers) != 3:
        raise ValueError(f"Expected 3 numeric values for the three years, got {len(numbers)}: {numbers}")
    return numbers


TABLE_MARKDOWN = """
||2012|2011|2010|
|-|-|-|-|
|balance as of january 1|$ 24412|$ 22505|$ 28520|
|current year increases|8028|17008|16219|
|write-offs net of recoveries and other|-12034 ( 12034 )|-15101 ( 15101 )|-22234 ( 22234 )|
|balance as of december 31|$ 20406|$ 24412|$ 22505|
"""

def main():
    parser = argparse.ArgumentParser(description="Compute the average bad debt allowance for the past three years.")
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    numbers = extract_numbers_from_balance(TABLE_MARKDOWN)
    # Compute arithmetic mean
    avg = sum(numbers) / len(numbers)
    # The correct answer expected is an integer (thousands), so round or cast to int
    # Here numbers sum to 67323 and divide by 3 -> 22441 exactly
    avg_int = int(round(avg))

    with open(args.output, 'w') as f:
        f.write(str(avg_int))

if __name__ == '__main__':
    main()