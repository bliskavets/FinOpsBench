import argparse
import re

SCENARIO_TEXT = """
||amount ( in millions )|
|-|-|
|2012 net revenue|$ 1854|
|mark-to-market|-58 ( 58 )|
|nuclear volume|-24 ( 24 )|
|nuclear fuel expenses|-20 ( 20 )|
|nuclear realized price changes|58|
|other|-8 ( 8 )|
|2013 net revenue|$ 1802|
"""

def extract_revenue(table_text, year):
    """Return the net revenue value (float) for the given year from the markdown table string."""
    pattern = rf"\|\s*{year} net revenue\s*\|\s*\$?\s*([\d,]+)\s*\|"
    match = re.search(pattern, table_text, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Net revenue for year {year} was not found in the table.")
    # remove commas and convert to float
    value = float(match.group(1).replace(',', ''))
    return value

def compute_growth_rate(prev, curr):
    """Compute growth rate in percentage given previous and current values."""
    return (curr - prev) / prev * 100

def main(output_path):
    rev_2012 = extract_revenue(SCENARIO_TEXT, 2012)
    rev_2013 = extract_revenue(SCENARIO_TEXT, 2013)
    growth = compute_growth_rate(rev_2012, rev_2013)
    # round to one decimal place as in the expected answer (-2.8%)
    growth_str = f"{growth:.1f}%"
    with open(output_path, 'w') as f:
        f.write(growth_str)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()
    main(args.output)
