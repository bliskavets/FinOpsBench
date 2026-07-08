import argparse
import re
import statistics


def parse_net_pension_cost(table_str: str):
    """Extract net pension cost values for 2019, 2018, 2017 from the markdown table."""
    # Find the line that starts with the row label (case-insensitive to be safe)
    pattern = re.compile(r"^\|\s*net pension cost\s*\|([^\n]+)$", re.IGNORECASE | re.MULTILINE)
    match = pattern.search(table_str)
    if not match:
        raise ValueError("Net pension cost row not found in the provided table.")

    row = match.group(1)  # This contains the cells after the first pipe in that row

    # Split the remaining cells by pipe and clean each value
    raw_values = [cell.strip() for cell in row.split('|') if cell.strip()]
    if len(raw_values) < 3:
        raise ValueError("Expected three yearly values for net pension cost.")

    cleaned_values = []
    for cell in raw_values[:3]:  # take 2019, 2018, 2017 in that order
        # Remove dollar signs, commas, parentheses and whitespace
        cell_clean = cell.replace('$', '').replace(',', '').strip()
        # Parentheses indicate negative numbers in finance, handle that
        if cell_clean.startswith('(') and cell_clean.endswith(')'):
            cell_clean = f"-{cell_clean[1:-1]}"
        # Now convert to float
        try:
            value = float(cell_clean)
        except ValueError:
            # Sometimes values might include other characters, try regex to extract number
            num_match = re.search(r"-?\d+\.?\d*", cell_clean)
            if not num_match:
                raise
            value = float(num_match.group())
        cleaned_values.append(value)

    return cleaned_values  # list of floats


def compute_average(values):
    return statistics.mean(values)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # The relevant part of the scenario as a markdown table (copied here for parsing)
    table_str = """
|( millions of dollars )|pension plans 2019|pension plans 2018|pension plans 2017|
|-|-|-|-|
|service cost|$ 134|$ 136|$ 110|
|interest cost|107|90|61|
|expected return on plan assets|( 180 )|( 154 )|( 112 )|
|amortization of prior service credit|( 13 )|( 13 )|( 14 )|
|amortization of loss|78|78|92|
|settlements|10|2|2014|
|net pension cost|$ 135|$ 137|$ 138|
|net pension cost included in the preceding table that is attributable to international plans|$ 32|$ 34|$ 43|
"""

    values = parse_net_pension_cost(table_str)
    avg_value = compute_average(values)

    # Round to one decimal as appears in the expected answer
    answer = f"{avg_value:.1f}"

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()