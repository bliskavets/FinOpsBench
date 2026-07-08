import argparse
import re

# The scenario table embedded as a multiline string for transparency
TABLE = """
|year ended december 31 ( in millions )|2015|2014|2013|
|-|-|-|-|
|legal expense|$ 2969|$ 2883|$ 11143|
|federal deposit insurance corporation-related ( 201cfdic 201d ) expense|1227|1037|1496|
"""

def _extract_number(cell: str) -> int:
    """Helper that strips everything except digits and returns the integer value."""
    # Remove any character that is not digit
    numbers = re.sub(r"[^0-9]", "", cell)
    return int(numbers)

def parse_table(table_markdown: str):
    """Parse the miniature markdown table into a dictionary structure.

    Returns: dict of {row_header: {year:int value}}
    """
    lines = [l.strip() for l in table_markdown.strip().split("\n") if l.strip()]
    # header is first line after the opening line
    header_parts = [h.strip() for h in lines[0].split("|") if h != ""]
    years = header_parts[1:]  # skip first col header

    data = {}
    # start from line index 2 (0-based), skip separator row
    for row_line in lines[2:]:
        parts = [p.strip() for p in row_line.split("|") if p != ""]
        row_name = parts[0].lower()
        values = parts[1:]
        year_value_map = {year:int(_extract_number(v)) for year, v in zip(years, values)}
        data[row_name] = year_value_map
    return data


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    data_dict = parse_table(TABLE)

    # The question asks for FDIC expense as a percent of legal expense.
    # Context in the scenario suggests the most recent year, i.e., 2015.
    year = "2015"
    fdic_expense = data_dict["federal deposit insurance corporation-related ( 201cfdic 201d ) expense"][year]
    legal_expense = data_dict["legal expense"][year]

    percent = (fdic_expense / legal_expense) * 100
    # Round to one decimal as in the expected answer (41.3%)
    answer = f"{percent:.1f}%"

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()