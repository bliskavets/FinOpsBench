import argparse
import csv
import io
from typing import List, Dict

def parse_table(table_markdown: str) -> List[Dict[str, str]]:
    """Parses the markdown table and returns list of dicts."""
    # Clean table lines (ignore separator rows starting with |- and header separator)
    lines = []
    for ln in table_markdown.strip().splitlines():
        ln = ln.strip()
        # Skip separator rows (e.g., |-| or |-|-|-| etc.)
        if ln.startswith('|-'):
            continue
        if not ln.startswith('|'):
            # ignore narrative rows, keep only table rows
            continue
        lines.append(ln)

    # Join lines and feed into csv reader
    csv_buffer = io.StringIO("\n".join(lines))
    reader = csv.reader(csv_buffer, delimiter='|')
    rows = []
    header = None
    for row in reader:
        # csv.reader keeps empty columns at beginning/end because of leading/trailing '|'
        # Remove empty strings resulting from leading/trailing '|'
        row = [cell.strip() for cell in row if cell.strip() != '']
        if not row:
            continue
        if header is None:
            header = row
            continue
        # Build dict
        if len(row) != len(header):
            # Malformed row – skip
            continue
        rows.append({header[i]: row[i] for i in range(len(header))})
    return rows


def compute_total_leased_sqft(rows: List[Dict[str, str]]) -> int:
    total = 0
    for r in rows:
        lease_flag = r.get('owned/leased facility', '').lower()
        if lease_flag.startswith('leased'):
            sqft_str = r.get('approximate square footage', '0').replace(',', '')
            try:
                sqft = int(sqft_str)
            except ValueError:
                sqft = 0
            total += sqft
    return total


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    TABLE_MARKDOWN = """
|distribution facility location|approximate square footage|owned/leased facility|
|-|-|-|
|frankfort new york ( a )|924000|owned|
|franklin kentucky|833000|owned|
|pendleton indiana|764000|owned|
|macon georgia|684000|owned|
|waco texas|666000|owned|
|casa grande arizona|650000|owned|
|hagerstown maryland ( b )|482000|owned|
|hagerstown maryland ( b )|309000|leased|
|waverly nebraska|592000|owned|
|seguin texas ( c )|71000|owned|
|lakewood washington|64000|leased|
|longview texas ( c )|63000|owned|
"""

    rows = parse_table(TABLE_MARKDOWN)
    total_leased_sqft = compute_total_leased_sqft(rows)

    # Write answer to file
    with open(args.output, 'w') as f:
        f.write(str(total_leased_sqft))


if __name__ == '__main__':
    main()
