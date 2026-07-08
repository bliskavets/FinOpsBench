import argparse
import re
import sys

SCENARIO_TABLE = """
|( in millions )|years ended december 31 2018|years ended december 31 2017|years ended december 31 % (  % ) change|
|-|-|-|-|
|net sales from products and systems integration|$ 5100|$ 4513|13% ( 13 % )|
|net sales from services and software|2243|1867|20% ( 20 % )|
|net sales|$ 7343|$ 6380|15% ( 15 % )|
"""

def extract_numeric(value: str) -> float:
    """Remove non-numeric characters (except dot) and return float."""
    cleaned = re.sub(r"[^0-9.]+", "", value)
    if cleaned == "":
        raise ValueError(f"Cannot parse numeric value from '{value}'")
    return float(cleaned)


def parse_table(table_markdown: str):
    """Parses the markdown table into a list of rows where each row is a list of cell strings."""
    rows = []
    for line in table_markdown.strip().splitlines():
        line = line.strip()
        # we only keep lines that start with '|' and have at least 2 columns
        if not line.startswith("|"):
            continue
        # Split on '|' but drop the first and last empty part if line ends with '|'
        parts = [p.strip() for p in line.split('|')]
        if parts and parts[0] == "":
            parts = parts[1:]
        if parts and parts[-1] == "":
            parts = parts[:-1]
        rows.append(parts)
    return rows


def compute_percentage_for_2017():
    rows = parse_table(SCENARIO_TABLE)
    # Identify header to get indices; assume first row is header
    header = rows[0]
    try:
        idx_2017 = header.index("years ended december 31 2017")
    except ValueError:
        # fallback if header slightly different by using substring match
        for i, h in enumerate(header):
            if "2017" in h and "years" in h:
                idx_2017 = i
                break
        else:
            raise RuntimeError("Could not locate 2017 column in table header")

    # similarly, locate total net sales row and services row
    net_sales_total_2017 = None
    services_sales_2017 = None
    for row in rows[2:]:  # skip header and separator row
        row_title = row[0].lower()
        if "net sales from services and software" in row_title:
            services_sales_2017 = extract_numeric(row[idx_2017])
        elif row_title == "net sales":
            net_sales_total_2017 = extract_numeric(row[idx_2017])
    if services_sales_2017 is None or net_sales_total_2017 is None:
        raise RuntimeError("Necessary rows not found in table")

    percentage = (services_sales_2017 / net_sales_total_2017) * 100
    # round to one decimal as in example (29.3%)
    percentage_rounded = round(percentage, 1)
    return f"{percentage_rounded}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=str, required=True)
    args = parser.parse_args()

    answer = compute_percentage_for_2017()

    # Write the answer to the specified output file
    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()
