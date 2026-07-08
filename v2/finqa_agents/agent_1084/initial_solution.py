import argparse
import re

# The table extracted from the scenario description
TABLE = """
|power plant|market|in service year|acquired|location|capacity - reactor type|license expiration date|
|-|-|-|-|-|-|-|
|pilgrim ( a )|is0-ne|1972|july 1999|plymouth ma|688 mw - boiling water|2032 ( a )|
|fitzpatrick ( b )|nyiso|1975|nov . 2000|oswego ny|838 mw - boiling water|2034 ( b )|
|indian point 3 ( c )|nyiso|1976|nov . 2000|buchanan ny|1041 mw - pressurized water|2015 ( c )|
|indian point 2 ( c )|nyiso|1974|sept . 2001|buchanan ny|1028 mw - pressurized water|2013 ( c )|
|vermont yankee ( d )|is0-ne|1972|july 2002|vernon vt|605 mw - boiling water|2032 ( d )|
|palisades ( e )|miso|1971|apr . 2007|covert mi|811 mw - pressurized water|2031 ( e )|
"""

def extract_total_boiling_capacity(table_markdown: str) -> int:
    total = 0
    # Split into lines, skip header lines (first two)
    lines = [ln.strip() for ln in table_markdown.strip().split('\n') if ln.strip().startswith('|')]
    # Skip header and separator lines
    if len(lines) >= 2:
        data_lines = lines[2:]
    else:
        data_lines = []

    for line in data_lines:
        # Remove leading and trailing pipe then split
        parts = [p.strip() for p in line.strip('|').split('|')]
        if len(parts) < 6:
            continue
        capacity_col = parts[5].lower()  # capacity - reactor type column
        # Check if reactor type is boiling water
        if 'boiling water' in capacity_col:
            # Extract the numeric capacity before 'mw'
            match = re.search(r'(\d+)\s*mw', capacity_col)
            if match:
                total += int(match.group(1))
    return total

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    result = extract_total_boiling_capacity(TABLE)
    # Write the result as a string
    with open(args.output, 'w') as f:
        f.write(str(result))

if __name__ == '__main__':
    main()