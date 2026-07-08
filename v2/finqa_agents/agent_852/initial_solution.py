import argparse
import re
from textwrap import dedent

TABLE_TEXT = dedent("""
|as of or for the year ended december 31 ( in millions )|2017|2016|2015|
|-|-|-|-|
|securities gains/ ( losses )|$ -78 ( 78 )|$ 132|$ 190|
|afs investment securities ( average )|219345|226892|264758|
|htm investment securities ( average )|47927|51358|50044|
|investment securities portfolio ( average )|267272|278250|314802|
|afs investment securities ( period-end )|200247|236670|238704|
|htm investment securities ( period-end )|47733|50168|49073|
|investment securities portfolio ( period 2013end )|247980|286838|287777|
""")


def _clean_numeric(cell: str) -> int:
    """Convert a table cell containing a numeric value into an int.

    The cell may include:
    - dollar signs
    - commas
    - parentheses for negatives
    - extra spaces
    """
    cell = cell.strip()
    if cell == "" or cell == "-":
        return 0
    # Handle values like "$ -78 ( 78 )" → -78
    # First, remove dollar signs and spaces
    cell = cell.replace("$", "").replace(",", "").replace(" ", "")
    # Detect negatives shown with parentheses e.g., (78)
    negative = False
    if cell.startswith("(") and cell.endswith(")"):
        negative = True
        cell = cell[1:-1]
    # After removing sign indicators, keep only digits and minus signs
    cell = re.sub(r"[^0-9\-]", "", cell)
    if cell == "":  # in case nothing left after cleaning
        return 0
    value = int(cell)
    if negative:
        value = -value
    return value


def parse_table(table_text: str):
    """Parse the markdown-like table into a dict of row_name -> {year: value}."""
    lines = [line for line in table_text.strip().split("\n") if line.strip().startswith("|")]
    header_parts = [part.strip() for part in lines[0].split("|")][1:-1]  # Skip empty at start and end
    years = header_parts[1:]  # "2017", "2016", "2015"

    data = {}
    for row in lines[2:]:  # skip header and alignment rows
        parts = [p.strip() for p in row.split("|")][1:-1]
        row_name = parts[0].lower()
        values = parts[1:]
        year_value_map = {years[i]: _clean_numeric(values[i]) for i in range(len(years))}
        data[row_name] = year_value_map
    return data


def main(output_path: str):
    table = parse_table(TABLE_TEXT)

    afs_2017 = table["afs investment securities ( average )"]["2017"]
    htm_2017 = table["htm investment securities ( average )"]["2017"]

    answer = "yes" if afs_2017 > htm_2017 else "no"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()
    main(args.output)
