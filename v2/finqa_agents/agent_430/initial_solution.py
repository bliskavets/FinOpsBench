import argparse
import re
import sys

# Scenario table copied from the prompt (only the relevant part).
TABLE = """
|( in millions )|gaap 2016|gaap 2015|gaap 2014|gaap 2016|gaap 2015|2014|
|-|-|-|-|-|-|-|
|operating income ( 1 )|$ 4570|$ 4664|$ 4474|$ 4674|$ 4695|$ 4563|
|total nonoperating income ( expense ) ( 1 ) ( 2 )|-108 ( 108 )|-69 ( 69 )|-49 ( 49 )|-108 ( 108 )|-70 ( 70 )|-56 ( 56 )|
|income before income taxes ( 2 )|$ 4462|$ 4595|$ 4425|$ 4566|$ 4625|$ 4507|
|income tax expense|$ 1290|$ 1250|$ 1131|$ 1352|$ 1312|$ 1197|
|effective tax rate|28.9% ( 28.9 % )|27.2% ( 27.2 % )|25.6% ( 25.6 % )|29.6% ( 29.6 % )|28.4% ( 28.4 % )|26.6% ( 26.6 % )|
"""


def clean_value(raw: str) -> float:
    """Remove $ , commas, parentheses, percent signs and convert to float."""
    # We only need integer values in millions; keep minus sign if present.
    raw = raw.strip()
    # Handle cases like "-108 ( 108 )" – take the first numeric token.
    # Also handle "$ 4570" etc.
    # Extract the first occurrence of -?\d+[\d,]*
    match = re.search(r"-?\d[\d,]*", raw)
    if not match:
        raise ValueError(f"Cannot parse numeric value from '{raw}'")
    num_str = match.group(0).replace(",", "")
    return float(num_str)


def parse_table(table_str: str):
    """Parse the markdown table into a list of rows where each row is list of cells."""
    rows = []
    for line in table_str.strip().splitlines():
        line = line.strip()
        if not line or line.startswith("|-"):  # ignore separator line
            continue
        if line.startswith("|"):
            # split by '|' and ignore first and last empty due to leading and trailing '|'
            parts = [cell.strip() for cell in line.split("|")[1:-1]]
            rows.append(parts)
    return rows


def get_net_income_2016():
    rows = parse_table(TABLE)
    # First row contains column headers after the row label column.
    header = rows[0]
    # We'll map header name to index.
    col_idx_gaap_2016 = header.index("gaap 2016")

    # Iterate rows to find operating income and income tax expense.
    operating_income = None
    income_tax_expense = None
    for r in rows[1:]:
        row_label = r[0].lower()
        if row_label.startswith("operating income"):
            operating_income = clean_value(r[col_idx_gaap_2016])
        elif row_label.startswith("income tax expense"):
            income_tax_expense = clean_value(r[col_idx_gaap_2016])
    if operating_income is None or income_tax_expense is None:
        raise ValueError("Failed to find required data in table")
    # According to the prompt's expected answer, net income = operating income - income tax expense
    net_income = operating_income - income_tax_expense
    # The values are in millions and are expected as integer.
    return str(int(net_income))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    answer = get_net_income_2016()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()