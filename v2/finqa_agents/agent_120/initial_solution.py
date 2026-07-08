import argparse
import re


def parse_number(cell: str):
    """Extract the first numeric value (as float) from a table cell string."""
    # Remove common finance formatting characters
    cleaned = cell.replace("$", "").replace(",", "").strip()
    # Look for a number (could be negative, could contain decimal point)
    m = re.search(r"-?\d+\.??\d*", cleaned)
    if not m:
        raise ValueError(f"No numeric value found in cell: {cell}")
    return float(m.group())


def extract_value(table_text: str, row_name: str, column_index: int = 3):
    """Return the numeric value from the desired row & column in the markdown table.

    column_index is 1-based *including* the first empty split that appears when
    we split a markdown row that starts with a leading pipe. For our table
    structure (|Row Name|2003|2002|change|) we want the 2002 column which is
    index 3 after the initial empty string.
    """
    for line in table_text.splitlines():
        # Identify the line that starts with the sought row name
        pattern = rf"\|\s*{re.escape(row_name)}\s*\|"
        if re.match(pattern, line):
            parts = [part.strip() for part in line.split("|")]
            try:
                cell = parts[column_index]
            except IndexError:
                raise ValueError(f"Could not locate column {column_index} in row '{row_name}'. Parsed parts: {parts}")
            return parse_number(cell)
    raise ValueError(f"Row '{row_name}' not found in table.")


def compute_operating_margin_2002(table_text: str) -> str:
    """Compute operating margin for 2002 from the markdown table."""
    net_sales_2002 = extract_value(table_text, "net sales")
    ebit_2002 = extract_value(table_text, "income before interest and taxes")

    margin_percent = (ebit_2002 / net_sales_2002) * 100
    # Round to the nearest whole percentage as is common in financial documents
    rounded = round(margin_percent)
    return f"{rounded}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # The markdown table extracted from the scenario (kept verbatim)
    table_text = """
|( in millions )|2003|2002|change|
|-|-|-|-|
|net sales|$ 1735.5|$ 1735.9|$ -0.4 ( 0.4 )|
|income before interest and taxes|$ 96.9|$ 145.3|$ -48.4 ( 48.4 )|
|interest expense net|-121.8 ( 121.8 )|-67.7 ( 67.7 )|-54.1 ( 54.1 )|
|income ( loss ) before taxes|-24.9 ( 24.9 )|77.6|-102.5 ( 102.5 )|
|( provision ) benefit for income taxes|10.5|-29.4 ( 29.4 )|39.9|
|net income ( loss )|$ -14.4 ( 14.4 )|$ 48.2|$ -62.6 ( 62.6 )|
"""

    answer = compute_operating_margin_2002(table_text)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
