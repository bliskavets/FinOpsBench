import argparse
import re
import json


def parse_table(table_str):
    """Parses the markdown table and returns a dict {year: value}."""
    year_value = {}
    # Match patterns like |2008|$ 317| or |2009|275|
    pattern = re.compile(r"\|(\d{4})\|\$?\s*([\d,]+)\|")
    for match in pattern.finditer(table_str):
        year = int(match.group(1))
        value = int(match.group(2).replace(',', ''))
        year_value[year] = value
    return year_value


def compute_decrease(year_value, start_year, next_year):
    """Returns decrease from start_year to next_year (start - next)."""
    if start_year not in year_value or next_year not in year_value:
        raise ValueError("Year values missing in table")
    return year_value[start_year] - year_value[next_year]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    # Embedding the relevant table from the scenario as multi-line string
    table_str = """
    |2008|$ 317|
    |-|-|
    |2009|275|
    |2010|236|
    |2011|214|
    |2012|191|
    |later years|597|
    |total minimum payments required|$ 1830|
    """

    year_value = parse_table(table_str)
    decrease = compute_decrease(year_value, 2008, 2009)

    # Write the result as plain string
    with open(args.output, 'w') as f:
        f.write(str(decrease))


if __name__ == "__main__":
    main()