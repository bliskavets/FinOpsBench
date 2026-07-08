import argparse
import re

TABLE_MARKDOWN = """
|( in millions )|2008|2007|2006|
|-|-|-|-|
|minimum rental ( a )|$ 245|$ 209|$ 172|
|contingent rental|22|33|28|
|sublease rentals|2013|2013|-7 ( 7 )|
|net rental expense|$ 267|$ 242|$ 193|
"""

def extract_contingent_rental_values(table_markdown: str):
    """Parse the markdown table and extract the numeric values for the
    'contingent rental' row as floats.
    """
    for line in table_markdown.splitlines():
        # Look for the row that starts with '|contingent rental'
        if line.lower().startswith('|contingent rental'):
            # Remove the leading and trailing pipe then split by pipe
            parts = line.strip().strip('|').split('|')
            # parts[0] is the row label, the rest are the yearly values
            raw_values = parts[1:]
            numbers = []
            for val in raw_values:
                # Remove any non numeric/decimal characters ( $, commas, parentheses, spaces )
                cleaned = re.sub(r'[^0-9.\-]', '', val)
                if cleaned == '' or cleaned == '-':
                    # Skip if value is empty or just a dash
                    continue
                try:
                    numbers.append(float(cleaned))
                except ValueError:
                    # If conversion fails, skip the value
                    continue
            return numbers
    # If row not found, raise error
    raise ValueError("Contingent rental row not found in the provided table.")

def compute_average(values):
    if not values:
        raise ValueError("No numeric values found to compute the average.")
    return sum(values) / len(values)

def main(output_path):
    values = extract_contingent_rental_values(TABLE_MARKDOWN)
    average = compute_average(values)
    # The expected answer format is a single number rounded to one decimal place.
    answer = f"{average:.1f}"
    with open(output_path, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute average contingent rental amount from markdown table.")
    parser.add_argument('--output', required=True, help='Path to the output file where the answer will be written.')
    args = parser.parse_args()
    main(args.output)
