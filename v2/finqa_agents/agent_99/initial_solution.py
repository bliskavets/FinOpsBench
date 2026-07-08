import argparse
import re

SCENARIO_TABLE = """
|company index|november 17 2011|december 31 2011|december 31 2012|december 31 2013|december 31 2014|december 31 2015|
|-|-|-|-|-|-|-|
|delphi automotive plc ( 1 )|$ 100.00|$ 100.98|$ 179.33|$ 285.81|$ 350.82|$ 418.67|
|s&p 500 ( 2 )|100.00|100.80|116.93|154.80|175.99|178.43|
|automotive supplier peer group ( 3 )|100.00|89.62|109.96|166.26|176.25|171.91|
"""

def extract_row(table: str, row_prefix: str):
    """Extract the row that starts with the given prefix (case insensitive)."""
    for line in table.splitlines():
        line = line.strip()
        if line.lower().startswith(f"|{row_prefix.lower()}"):
            return line
    raise ValueError(f"Row starting with '{row_prefix}' not found")

def parse_values_from_row(row: str):
    """Return list of cell strings (without the leading and trailing pipes)."""
    cells = [c.strip() for c in row.strip().strip('|').split('|')]
    return cells

def parse_number(cell: str):
    """Convert a table cell value like '$ 418.67' to float 418.67."""
    # Remove anything that is not digit, dot or minus sign
    cleaned = re.sub(r'[^0-9.\-]', '', cell)
    if cleaned == '':
        raise ValueError(f"Could not parse numeric value from cell '{cell}'")
    return float(cleaned)

def compute_total_return(initial: float, final: float) -> float:
    """Compute percentage total return."""
    return (final - initial) / initial * 100.0

def main():
    # Extract Delphi row
    delphi_row = extract_row(SCENARIO_TABLE, "delphi automotive plc")
    values = parse_values_from_row(delphi_row)
    # Column order (after company index) is defined by table header:
    # [company index, nov 17 2011, dec 31 2011, dec 31 2012, dec 31 2013, dec 31 2014, dec 31 2015]
    initial_value = parse_number(values[1])  # nov 17 2011
    final_value = parse_number(values[6])    # dec 31 2015
    total_return_pct = compute_total_return(initial_value, final_value)
    # Format with two decimals following the example "318.67%"
    answer = f"{total_return_pct:.2f}%"
    return answer

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written")
    args = parser.parse_args()

    result = main()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(result)
