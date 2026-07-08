import argparse
import re


def split_row(line: str):
    """Split a markdown-table row into a list of cells.
    Leading/trailing pipes are ignored, internal whitespace trimmed.
    """
    line = line.strip()
    if line.startswith('|'):
        line = line[1:]
    if line.endswith('|'):
        line = line[:-1]
    return [cell.strip() for cell in line.split('|')]


def parse_table(table_str: str):
    """Parses a markdown-style table into a list of dicts.

    The provided table starts with a double pipe (||owned|leased|...) which means
    that the first *column header* is missing.  We restore it as ``segment`` so
    that the first data cell (e.g., *aeronautics*) is properly captured.
    """
    lines = [ln for ln in table_str.strip().splitlines() if ln.strip()]

    # Filter only rows that actually look like table lines (contain a pipe)
    table_lines = [ln for ln in lines if '|' in ln]
    if not table_lines:
        return []

    # ------------------------------------------------------------------
    # Header row
    # ------------------------------------------------------------------
    header_cells = split_row(table_lines[0])
    if header_cells[0] == '':
        # The table starts with an empty header cell – inject a proper name.
        header_cells[0] = 'segment'
    headers = [h.lower().strip() for h in header_cells]

    rows = []
    for ln in table_lines[1:]:
        # Skip separator rows (composed solely of dashes, pipes and spaces)
        if re.fullmatch(r'[\-| ]+', ln.strip()):
            continue
        cells = split_row(ln)
        # Pad or truncate cells to match the header length
        if len(cells) < len(headers):
            cells += [''] * (len(headers) - len(cells))
        elif len(cells) > len(headers):
            cells = cells[:len(headers)]
        row_dict = {headers[i]: cells[i] for i in range(len(headers))}
        rows.append(row_dict)
    return rows


def safe_float(value):
    try:
        return float(value)
    except (ValueError, TypeError):
        return None


def compute_percentage(table_rows, segment_name):
    segment_total = None
    overall_total = None
    for row in table_rows:
        name = row.get('segment', '').lower().strip()
        if name == segment_name:
            segment_total = safe_float(row.get('total'))
        elif name == 'total':
            overall_total = safe_float(row.get('total'))
    if segment_total is None or overall_total in (None, 0):
        raise ValueError("Required data not found in the table or division by zero.")
    pct = round(segment_total / overall_total * 100)
    return f"{pct}%"


def main(output_path):
    # The markdown-style table copied from the scenario description
    table_markdown = """
    ||owned|leased|u.s . government- owned|total|
    |-| -| -| -| -|
    |aeronautics|5.8|2.7|14.2|22.7|
    |information systems & global solutions|2.5|5.7|2014|8.2|
    |missiles and fire control|4.2|5.1|1.3|10.6|
    |mission systems and training|5.8|5.3|0.4|11.5|
    |space systems|8.5|1.6|7.9|18.0|
    |corporate activities|3.0|0.9|2014|3.9|
    |total|29.8|21.3|23.8|74.9|
    """

    rows = parse_table(table_markdown)
    answer = compute_percentage(rows, 'missiles and fire control')
    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    main(args.output)
