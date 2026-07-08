import argparse
import re

def parse_table(table_text: str):
    """Parse pipe-separated table and return list of rows (list of cells)."""
    rows = []
    for line in table_text.strip().splitlines():
        # ignore header separator or empty lines
        if not line.strip():
            continue
        # Only consider lines that contain the pipe separator more than once
        if line.count('|') < 1:
            continue
        cells = [c.strip() for c in line.split('|') if c.strip()!='']
        if cells:
            rows.append(cells)
    return rows

SCENARIO_TABLE = """
|plan category|number of shares of common stock to be issued upon exercise of outstanding options warrants and rights ( a ) 123|weighted-average exercise price of outstanding stock options ( b )|number of securities remaining available for future issuance under equity compensation plans ( excluding securities reflected in column ( a ) ) ( c ) 4|
|equity compensation plans approved by security holders|15563666|9.70|41661517|
|equity compensation plans not approved by security holders|none|||"""


def main(output_path: str):
    # Parse the embedded table text
    rows = parse_table(SCENARIO_TABLE)

    # Find the row corresponding to the requested plan category
    target_row = None
    for row in rows:
        # The first cell holds the category
        if row[0].lower().startswith("equity compensation plans approved"):
            target_row = row
            break

    if target_row is None:
        raise ValueError("Target plan category not found in the table.")

    # Extract number of shares (column index 1) and weighted-average exercise price (column index 2)
    shares_str = target_row[1]
    price_str = target_row[2]

    # Convert number of shares to integer (remove any commas just in case)
    shares = int(re.sub(r'[^0-9]', '', shares_str))
    price = float(price_str)

    # Compute total value in millions, rounded to one decimal place
    total_value_millions = round(shares * price / 1_000_000, 1)

    # Write the answer
    with open(output_path, 'w') as f:
        f.write(f"{total_value_millions}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()
    main(args.output)