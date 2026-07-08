import argparse
import re

# Scenario description and table as given (simplified to contain only the table part that we need)
TABLE_STR = """
||2018|2017|2016|
|-|-|-|-|
|risk free rate|1.61% ( 1.61 % ) - 2.14% ( 2.14 % )|0.65% ( 0.65 % ) - 1.57% ( 1.57 % )|0.49% ( 0.49 % ) - 1.27% ( 1.27 % )|
|dividend yield|3.884% ( 3.884 % )|3.573% ( 3.573 % )|3.634% ( 3.634 % )|
|volatility|15.05% ( 15.05 % ) - 17.18% ( 17.18 % )|20.43% ( 20.43 % ) - 21.85% ( 21.85 % )|18.41% ( 18.41 % ) - 19.45% ( 19.45 % )|
|requisite service period|3 years|3 years|3 years|
"""


def extract_dividend_yields(table_str: str):
    """Parses the table string and extracts a dict of {year: dividend_yield_float}."""
    dividend_line = None
    for line in table_str.splitlines():
        # find the line that starts with |dividend yield|
        if line.strip().lower().startswith('|dividend yield'):
            dividend_line = line
            break
    if dividend_line is None:
        raise ValueError("Dividend yield row not found in the table.")

    # Split the row by '|' and ignore the first two empty columns caused by markdown formatting
    parts = [p.strip() for p in dividend_line.split('|') if p.strip()]
    # After filtering, parts[0] should be 'dividend yield', followed by 2018, 2017, 2016 values in order
    if len(parts) < 4 or parts[0].lower() != 'dividend yield':
        raise ValueError("Unexpected dividend yield row format.")

    years = ['2018', '2017', '2016']
    yields = {}
    for year, raw_val in zip(years, parts[1:]):
        # Extract the first occurrence of a number followed by '%' before any parenthesis
        match = re.search(r"([0-9]+\.[0-9]+)%", raw_val)
        if not match:
            raise ValueError(f"Percentage not found for year {year}.")
        yields[year] = float(match.group(1))
    return yields


def find_highest_dividend_yield(yields_dict):
    """Returns the highest dividend yield as a formatted percentage string with three decimals."""
    max_val = max(yields_dict.values())
    return f"{max_val:.3f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the highest dividend yield for 2016-2018.")
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    yields_dict = extract_dividend_yields(TABLE_STR)
    answer = find_highest_dividend_yield(yields_dict)

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    main()
