import argparse
import re
import json

SCENARIO = """
entergy corporation and subsidiaries management's financial discussion and analysis methodology of computing massachusetts state income taxes resulting from legislation passed in the third quarter 2008 , which resulted in an income tax benefit of approximately $ 18.8 million .
these factors were partially offset by : income taxes recorded by entergy power generation , llc , prior to its liquidation , resulting from the redemption payments it received in connection with its investment in entergy nuclear power marketing , llc during the third quarter 2008 , which resulted in an income tax expense of approximately $ 16.1 million ; book and tax differences for utility plant items and state income taxes at the utility operating companies , including the flow-through treatment of the entergy arkansas write-offs discussed above .
...
----
Table:

||2009|2008|2007|
|-|-|-|-|
|net debt to net capital at the end of the year|53.5% ( 53.5 % )|55.6% ( 55.6 % )|54.7% ( 54.7 % )|
|effect of subtracting cash from debt|3.8% ( 3.8 % )|4.1% ( 4.1 % )|2.9% ( 2.9 % )|
|debt to capital at the end of the year|57.3% ( 57.3 % )|59.7% ( 59.7 % )|57.6% ( 57.6 % )|
----
"""

ROW_KEY = "debt to capital at the end of the year"


def extract_percent(value: str) -> float:
    """Extract numeric percentage value from a string like '57.3% ( 57.3 % )'"""
    # find first number (can contain decimal)
    match = re.search(r"(-?\d+\.\d+|-?\d+)", value)
    if not match:
        raise ValueError(f"No numeric value found in '{value}'")
    return float(match.group(0))


def parse_table(scenario: str):
    """Parse the markdown like table and return dict[row_key][year] -> percentage float"""
    # isolate table section between the two '----' lines
    table_match = re.search(r"----\s*Table:(.*?)----", scenario, re.S)
    if not table_match:
        raise ValueError("Table section not found in scenario text")
    table_text = table_match.group(1).strip()

    # split table into lines ignoring markdown header lines
    lines = [line.strip() for line in table_text.splitlines() if line.strip()]

    # We expect the header line first that includes years, ignore leading column separators
    header_line = lines[0]
    header_parts = [p for p in header_line.split('|') if p]
    # header_parts now like ['2009', '2008', '2007']
    years = header_parts

    data = {}
    # Iterate over data rows starting from third line (skip header separator line too)
    for line in lines[2:]:
        parts = [p.strip() for p in line.split('|') if p.strip()]
        if len(parts) < len(years) + 1:
            continue  # malformed row
        row_key = parts[0].lower()
        values = parts[1:len(years)+1]
        data[row_key] = {year: extract_percent(val) for year, val in zip(years, values)}
    return data


def compute_change(data: dict, row_key: str, year_from: str, year_to: str) -> float:
    """Compute change in percentage points from year_from to year_to (to-from)."""
    if row_key not in data:
        raise KeyError(f"Row '{row_key}' not found in table data")
    row_data = data[row_key]
    return row_data[year_to] - row_data[year_from]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write answer')
    args = parser.parse_args()

    table_data = parse_table(SCENARIO)
    change = compute_change(table_data, ROW_KEY, '2008', '2009')
    # Format with one decimal place, ensure sign if negative
    answer = f"{change:+.1f}" if change < 0 else f"{change:.1f}"

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    main()
