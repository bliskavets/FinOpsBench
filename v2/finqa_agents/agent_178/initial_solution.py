import argparse

SCENARIO_TABLE = """||12/31/2010|12/31/2011|12/31/2012|12/31/2013|12/31/2014|12/31/2015|
|-|-|-|-|-|-|-|
|united parcel service inc .|$ 100.00|$ 103.88|$ 107.87|$ 158.07|$ 171.77|$ 160.61|
|standard & poor 2019s 500 index|$ 100.00|$ 102.11|$ 118.43|$ 156.77|$ 178.22|$ 180.67|
|dow jones transportation average|$ 100.00|$ 100.01|$ 107.49|$ 151.97|$ 190.08|$ 158.23|"""

TARGET_ENTITY = "united parcel service inc ."
START_DATE = "12/31/2010"
END_DATE = "12/31/2015"


def _split_md_row(line: str):
    """Split a markdown table row into cells while preserving empty leading column."""
    # Remove *all* leading and trailing pipe symbols so that .split works cleanly
    while line.startswith('|'):
        line = line[1:]
    while line.endswith('|'):
        line = line[:-1]
    return [cell.strip() for cell in line.split('|')]


def parse_table_markdown(md_table: str):
    """Parse the very small markdown table into headers & rows (list of list)."""
    lines = [ln.rstrip() for ln in md_table.strip().splitlines() if ln.strip()]
    # Header is first line, separator is second line, rest are data rows
    header_tokens = _split_md_row(lines[0])
    # The first header column is empty (acts as a stub for the entity name). Replace with a label.
    if header_tokens[0] == '':
        header_tokens[0] = 'Entity'

    data_lines = lines[2:]  # skip header & separator rows
    rows = [_split_md_row(ln) for ln in data_lines]
    return header_tokens, rows


def dollar_to_float(s: str) -> float:
    """Convert strings like "$ 100.00" to 100.00 (float)."""
    return float(s.replace('$', '').replace(',', '').strip())


def extract_return_percentage():
    headers, rows = parse_table_markdown(SCENARIO_TABLE)

    try:
        start_idx = headers.index(START_DATE)
        end_idx = headers.index(END_DATE)
    except ValueError:
        raise RuntimeError("Required date columns not found in the table header")

    target_row = next((row for row in rows if row[0].lower() == TARGET_ENTITY.lower()), None)
    if target_row is None:
        raise RuntimeError("Target entity not found in the table body")

    start_value = dollar_to_float(target_row[start_idx])
    end_value = dollar_to_float(target_row[end_idx])

    pct_return = (end_value - start_value) / start_value * 100
    return f"{pct_return:.2f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    answer = extract_return_percentage()

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()