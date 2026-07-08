import argparse
import re

TABLE_STR = """
|( dollars in millions )|years ended december 31 , 2012|years ended december 31 , 2011|years ended december 31 , 2010|
|-|-|-|-|
|case reserves reported by ceding companies|$ 138.4|$ 145.6|$ 135.4|
|additional case reserves established by the company ( assumed reinsurance ) ( 1 )|90.6|102.9|116.1|
|case reserves established by the company ( direct insurance )|36.7|40.6|38.9|
|incurred but not reported reserves|177.1|210.9|264.4|
|gross reserves|442.8|499.9|554.8|
|reinsurance receivable|-17.1 ( 17.1 )|-19.8 ( 19.8 )|-21.9 ( 21.9 )|
|net reserves|$ 425.7|$ 480.2|$ 532.9|
"""

def extract_gross_reserves(table_str: str):
    """Return gross reserves for 2012 and 2011 as floats (2012, 2011)."""
    # Look for the line that starts with |gross reserves|
    for line in table_str.splitlines():
        if line.lower().startswith('|gross reserves'):
            # Remove leading and trailing '|', then split by '|'
            parts = line.strip('|').split('|')
            # Expected format: ["gross reserves", "442.8", "499.9", "554.8"]
            if len(parts) < 3:
                raise ValueError("Unexpected gross reserves row format")
            value_2012 = float(parts[1].replace('$', '').strip())
            value_2011 = float(parts[2].replace('$', '').strip())
            return value_2012, value_2011
    raise ValueError("Gross reserves row not found")

def compute_percentage_change(new: float, old: float) -> float:
    """Compute percentage change from old to new."""
    return (new - old) / old * 100.0

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    value_2012, value_2011 = extract_gross_reserves(TABLE_STR)
    pct_change = compute_percentage_change(value_2012, value_2011)
    # Round to one decimal place as appears in correct answer
    answer = f"{pct_change:.1f}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()
