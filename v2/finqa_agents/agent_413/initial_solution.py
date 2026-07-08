import argparse
import re
import sys
from pathlib import Path

SCENARIO_TABLE = """
|year ended december 31 ( in millions )|2015|2014|2013|
|-|-|-|-|
|net income|$ 3624|$ 3297|$ 2122|
|deferred gains ( losses ) on cash flow hedges net|-21 ( 21 )|25|-5 ( 5 )|
|employee benefit obligations net|60|-106 ( 106 )|95|
|currency translation adjustments net|-121 ( 121 )|-62 ( 62 )|-41 ( 41 )|
|comprehensive income|3542|3154|2171|
|net ( income ) loss attributable to noncontrolling interests|-210 ( 210 )|-182 ( 182 )|-154 ( 154 )|
|other comprehensive ( income ) loss attributable to noncontrolling interests|29|2014|2014|
|comprehensive income attributable to nbcuniversal|$ 3361|$ 2972|$ 2017|
"""


def clean_number(value: str) -> float:
    """Convert a cell value like "$ 3361" or "-21 ( 21 )" to numeric."""
    # Remove anything inside parentheses (these are usually explanatory repeats)
    value = re.sub(r"\([^)]*\)", "", value)
    # Remove $ and commas and spaces
    value = value.replace("$", "").replace(",", "").strip()
    # After cleaning, the string should contain a number possibly with sign
    try:
        return float(value)
    except ValueError:
        # If not convertible, raise error to surface parsing issues
        raise


def extract_values(table_md: str, row_name: str, year_columns=("2015", "2014")) -> tuple:
    """Extract numeric values for the given row_name for specified years."""
    lines = [line for line in table_md.strip().split("\n") if line.strip()]
    header = lines[0].split("|")
    header = [h.strip() for h in header if h != ""]
    # Map year to column index
    year_idx = {year: header.index(year) for year in year_columns}
    # Search for row
    for line in lines:
        if row_name.lower() in line.lower():
            cells = [c.strip() for c in line.split("|") if c != ""]
            # cells[0] is row name
            values = [clean_number(cells[year_idx[year]]) for year in year_columns]
            return tuple(values)
    raise ValueError(f"Row '{row_name}' not found")


def compute_percentage_change(new_val: float, old_val: float) -> str:
    change = (new_val - old_val) / old_val * 100
    # Round to nearest integer for presentation as in financial statements
    rounded = round(change)
    return f"{rounded}%"


def main(output_path: Path):
    # Extract values
    val_2015, val_2014 = extract_values(
        SCENARIO_TABLE,
        "comprehensive income attributable to nbcuniversal",
        year_columns=("2015", "2014"),
    )
    answer = compute_percentage_change(val_2015, val_2014)
    output_path.write_text(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()
    output_file = Path(args.output)
    main(output_file)
