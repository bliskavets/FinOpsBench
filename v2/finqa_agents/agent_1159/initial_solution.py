import argparse
import re

scenario = """
25feb201400255845 performance graph the following graph compares the performance of our common stock with that of the s&p 500 index and the s&p 500 healthcare equipment index .
the cumulative total return listed below assumes an initial investment of $ 100 on december 31 , 2008 and reinvestment of dividends .
comparison of five year cumulative total return 2008 2009 2010 2011 20132012 edwards lifesciences s&p 500 s&p 500 healthcare equipment december 31 .

----
Table:

|total cumulative return|2009|2010|2011|2012|2013|
|-|-|-|-|-|-|
|edwards lifesciences|$ 158.05|$ 294.23|$ 257.32|$ 328.19|$ 239.34|
|s&p 500|126.46|145.51|148.59|172.37|228.19|
|s&p 500 healthcare equipment index|120.83|117.02|123.37|145.84|186.00|
----
.
"""

def parse_table(table_markdown: str):
    """Parse markdown table into list of rows (each row is list of cells)."""
    lines = [line.strip() for line in table_markdown.strip().splitlines() if line.strip()]
    # Keep only lines that begin with '|' and have '|' separators
    lines = [line for line in lines if line.startswith('|') and line.count('|') >= 2]
    rows = []
    for line in lines:
        # remove leading and trailing '|'
        if line.startswith('|'):
            line = line[1:]
        if line.endswith('|'):
            line = line[:-1]
        cells = [cell.strip() for cell in line.split('|')]
        rows.append(cells)
    return rows

def extract_cumulative_value(rows, target_row_name: str, target_year: str):
    header = rows[0]
    try:
        year_idx = header.index(target_year)
    except ValueError:
        raise ValueError(f"Year {target_year} not found in header")

    # search for row
    for row in rows[2:]:  # skip header and separator
        if row[0].strip().lower() == target_row_name.lower():
            value_cell = row[year_idx]
            # Remove any non-digit/period characters, e.g., '$', ','
            number_str = re.sub(r'[^0-9.\-]', '', value_cell)
            return float(number_str)
    raise ValueError(f"Row with name {target_row_name} not found")


def compute_cumulative_percentage(starting_value: float, ending_value: float) -> float:
    """Return percentage change from starting_value to ending_value."""
    return ending_value - starting_value


def main(output_path: str):
    # isolate the markdown table part between 'Table:' and '----' that follows
    try:
        table_part = scenario.split('Table:')[1]
    except IndexError:
        raise RuntimeError("Table section not found in scenario")
    # The table ends before the next '----'
    table_part = table_part.split('----')[0]

    rows = parse_table(table_part)
    ending_value = extract_cumulative_value(rows, 'edwards lifesciences', '2013')
    cumulative_percentage = compute_cumulative_percentage(100.0, ending_value)

    answer = f"{cumulative_percentage:.2f}%"
    with open(output_path, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()
    main(args.output)
