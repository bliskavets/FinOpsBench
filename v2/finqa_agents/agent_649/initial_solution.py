import argparse
import re

# Table extracted from the scenario description (kept here as a raw multi-line string)
TABLE_MD = """
|other commercial commitmentsmillions|total|amount of commitment expiration per period 2015|amount of commitment expiration per period 2016|amount of commitment expiration per period 2017|amount of commitment expiration per period 2018|amount of commitment expiration per period 2019|amount of commitment expiration per period after2019|
|-|-|-|-|-|-|-|-|
|credit facilities [a]|$ 1700|$ -|$ -|$ -|$ -|$ 1700|$ -|
|receivables securitization facility [b]|650|-|-|650|-|-|-|
|guarantees [c]|82|12|26|10|11|8|15|
|standby letters of credit [d]|40|34|6|-|-|-|-|
|total commercialcommitments|$ 2472|$ 46|$ 32|$ 660|$ 11|$ 1708|$ 15|
"""

def parse_markdown_table(table_md: str):
    """Parse a simple pipe-separated markdown table into a list of rows (list of str)."""
    rows = []
    for line in table_md.strip().splitlines():
        line = line.strip()
        if not line.startswith('|'):
            continue  # ignore non-table lines
        # split on '|' and drop first/last empty elements
        parts = [part.strip() for part in line.split('|')][1:-1]
        rows.append(parts)
    # first row is header, second is separator
    header = rows[0]
    data_rows = rows[2:]  # skip header and separator row
    return header, data_rows


def dollar_to_float(value: str) -> float:
    """Convert strings like "$ 2472" or "650" or "$ -" to float."""
    value = value.strip()
    if value in {'-', '$ -', ''}:
        return 0.0
    # remove dollar signs, commas, spaces
    value = re.sub(r'[,$]', '', value)
    value = value.replace('$', '').strip()
    try:
        return float(value)
    except ValueError:
        return 0.0


def compute_percentage() -> str:
    header, rows = parse_markdown_table(TABLE_MD)
    # locate columns we care about
    header_lower = [h.lower() for h in header]
    total_col = header_lower.index('total')
    after_2019_col = None
    for idx, h in enumerate(header_lower):
        if 'after2019' in h.replace(' ', ''):
            after_2019_col = idx
            break
    if after_2019_col is None:
        raise ValueError("After 2019 column not found")

    # find the row with total commercial commitments
    for row in rows:
        first_cell = row[0].lower().replace(' ', '')
        if first_cell.startswith('totalcommercialcommitments'):
            total_value = dollar_to_float(row[total_col])
            after_2019_value = dollar_to_float(row[after_2019_col])
            break
    else:
        raise ValueError("Total commercial commitments row not found")

    if total_value == 0:
        raise ValueError("Total commitments cannot be zero")

    percent = (after_2019_value / total_value) * 100
    # round to one decimal place
    percent_rounded = round(percent, 1)
    # format without leading zero if less than 1
    if percent_rounded < 1:
        answer = f".{str(percent_rounded).split('.')[-1]}%"  # e.g., .6%
    else:
        answer = f"{percent_rounded}%"
    return answer


def main():
    parser = argparse.ArgumentParser(description="Compute percent of total commitments greater than 5 years.")
    parser.add_argument('--output', required=True, help='File to write the answer into')
    args = parser.parse_args()

    answer = compute_percentage()
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()