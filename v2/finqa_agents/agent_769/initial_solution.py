import argparse
import re

def extract_table_entries(text):
    """Extract year and loss value from markdown-like table rows."""
    pattern = re.compile(r"\|(\d{4})\|\s*\$?\s*([\d,]+(?:\.\d+)?)")
    entries = {}
    for match in pattern.finditer(text):
        year = int(match.group(1))
        value_str = match.group(2).replace(',', '')
        value = float(value_str)
        entries[year] = value
    return entries

def calculate_accumulated_losses(entries, start_year, end_year):
    total = 0.0
    for year in range(start_year, end_year + 1):
        if year in entries:
            total += entries[year]
        else:
            raise ValueError(f"Data for year {year} not found in table.")
    return total

SCENARIO_WITH_TABLE = """
|calendar year:|pre-tax catastrophe losses|
|-|-|
|( dollars in millions )||
|2014|$ 62.2|
|2013|195.0|
|2012|410.0|
|2011|1300.4|
|2010|571.1|
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    entries = extract_table_entries(SCENARIO_WITH_TABLE)
    total_loss = calculate_accumulated_losses(entries, 2010, 2013)

    # Format to two decimal places as in the expected answer
    answer = f"{total_loss:.2f}"
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()
