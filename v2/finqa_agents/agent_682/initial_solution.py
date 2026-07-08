import argparse
import re

def extract_amount(line: str) -> float:
    """Extracts numeric value from a table line like '|developed technology and know how|12300|' or with $ and commas."""
    # remove everything except digits, dot and minus sign
    cleaned = re.sub(r'[^0-9\.-]', '', line)
    # handle parentheses for negative numbers
    if cleaned.startswith('(') and cleaned.endswith(')'):
        cleaned = '-' + cleaned[1:-1]
    if cleaned == '':
        raise ValueError(f"No numeric value found in line: {line}")
    return float(cleaned)


def main():
    parser = argparse.ArgumentParser(description="Compute portion of purchase price related to developed technology.")
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    # Multi-line string that represents the table as it appears in the scenario description
    table_text = """
    |net tangible assets acquired as of september 18 2007|$ 2800|
    |-|-|
    |developed technology and know how|12300|
    |customer relationship|17000|
    |trade name|2800|
    |deferred income tax liabilities net|-9500 ( 9500 )|
    |goodwill|47800|
    |final purchase price|$ 73200|
    """

    developed_technology = None
    final_purchase_price = None

    # Iterate over each line of the table to find the required amounts
    for line in table_text.split('\n'):
        lower_line = line.lower()
        if 'developed technology' in lower_line:
            developed_technology = extract_amount(lower_line)
        elif 'final purchase price' in lower_line:
            final_purchase_price = extract_amount(lower_line)

    if developed_technology is None or final_purchase_price is None:
        raise RuntimeError("Failed to locate necessary values in the table.")

    portion_percent = round(developed_technology / final_purchase_price * 100, 1)
    answer = f"{portion_percent}%"

    # Write the answer to the specified output file
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()
