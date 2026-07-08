import argparse
import re

# The scenario description including the table (for the purpose of this initial
# solution we embed the text directly – an automated agent will later receive
# the description via its prompt and will need to reason with the provided
# tools rather than with this raw text).
SCENARIO_WITH_TABLE = """
d u k e r e a l t y c o r p o r a t i o n 1 6 2 0 0 2 a n n u a l r e p o r t management 2019s discussion and analysis of financial conditionand results of operations the indenture governing the company 2019s unsecured notes also requires the company to comply with financial ratios and other covenants regarding the operations of the company .
...
----
Table:

||2002|2001|2000|
|-|-|-|-|
|tenant improvements|$ 28011|$ 18416|$ 31955|
|leasing costs|17975|13845|17530|
|building improvements|13373|10873|6804|
|totals|$ 59359|$ 43134|$ 56289|
----
."""


def extract_numeric(cell: str) -> int:
    """Helper that extracts a numeric value from a table cell, removing dollar
    signs, commas and whitespace."""
    # Remove anything that is not digit or comma
    cleaned = re.sub(r"[^0-9,]", "", cell)
    # Remove commas and convert to int
    return int(cleaned.replace(",", "")) if cleaned else 0


def parse_table(text: str):
    """Parses the markdown-style table and returns a dict[row][year] = value."""
    # Locate the table delimiter lines
    table_lines = []
    in_table = False
    for line in text.splitlines():
        if line.strip().startswith("||"):
            in_table = True
        if in_table:
            table_lines.append(line.strip())
            # End of table marked by an empty line or a line starting with '----'
            if line.strip().startswith("----"):
                break

    if not table_lines:
        raise ValueError("Table not found in the provided text")

    # The first meaningful line is header e.g. ||2002|2001|2000|
    header_line = table_lines[0]
    years = [cell.strip() for cell in header_line.split("|") if cell.strip()]
    # Convert to int years list
    years = [int(y) for y in years]

    # Skip the second line (markdown separator |-|-|-|-|)
    data_rows = table_lines[2:]

    table = {}
    for row in data_rows:
        if not row or row.startswith("----"):
            continue
        cells = [c.strip() for c in row.split("|") if c.strip()]
        if not cells:
            continue
        row_name, *values = cells
        table[row_name.lower()] = {year: extract_numeric(val) for year, val in zip(years, values)}
    return table


def compute_leasing_percentage(table: dict, year: int) -> float:
    leasing = table["leasing costs"][year]
    total = table["totals"][year]
    if total == 0:
        raise ZeroDivisionError("Total value for the year is zero – cannot compute percentage.")
    return round(leasing / total * 100, 1)  # one decimal place as in 30.3%


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer should be written")
    args = parser.parse_args()

    table = parse_table(SCENARIO_WITH_TABLE)
    percent = compute_leasing_percentage(table, 2002)
    answer = f"{percent}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
