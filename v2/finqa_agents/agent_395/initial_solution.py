import argparse
import re


def parse_markdown_table(table_text: str):
    """Parses a simple markdown table and returns (years, rows_dict).

    years -> list[int]               # e.g. [2015, 2014, 2013]
    rows_dict -> dict[str, dict[int, float]]
                  metric_name_lower -> {year: numeric_value}
    """
    # Split non-empty trimmed lines
    lines = [ln.strip() for ln in table_text.strip().split('\n') if ln.strip()]

    # ------------------------------------------------------------------
    # 1️⃣  Find header line (the one that contains the years).
    # ------------------------------------------------------------------
    header_line = None
    for ln in lines:
        if re.search(r"\|\s*20\d{2}\s*\|", ln):  # crude year detector
            header_line = ln
            break
    if header_line is None:
        raise ValueError("Header line with years not found in table text.")

    # Extract header cells (keep only numeric year cells)
    header_cells = [c.strip() for c in header_line.split('|') if c.strip()]
    years = [int(c) for c in header_cells if c.isdigit()]

    # ------------------------------------------------------------------
    # 2️⃣  Parse data rows that follow the header (ignore separator rows).
    # ------------------------------------------------------------------
    rows_dict = {}
    start_idx = lines.index(header_line) + 1  # rows after header
    for ln in lines[start_idx:]:
        if set(ln.replace('|', '').strip()) <= {'-', ':'}:  # separator row
            continue
        cells = [c.strip() for c in ln.split('|')]
        # Remove possible first/last empty splits caused by leading/trailing '|'
        if cells and cells[0] == '':
            cells = cells[1:]
        if cells and cells[-1] == '':
            cells = cells[:-1]
        if len(cells) < len(years) + 1:
            continue  # malformed row; skip

        metric_name = cells[0].lower()
        value_cells = cells[1: len(years) + 1]
        year_value_map = {}
        for y, val in zip(years, value_cells):
            # Remove $ , kmt and other text; keep minus sign and digits & dot
            val_clean = re.sub(r"[^0-9.\-]", '', val)
            if val_clean == '':
                continue
            year_value_map[y] = float(val_clean)
        rows_dict[metric_name] = year_value_map

    return years, rows_dict


def compute_percentage(rows_dict: dict, year: int) -> str:
    """Compute percentage of intersegment sales / total sales for given year."""
    intersegment = rows_dict['intersegment sales'][year]
    total_sales = rows_dict['total sales'][year]
    percentage = (intersegment / total_sales) * 100
    return f"{percentage:.2f}%"


def main(table_text: str) -> str:
    _, rows_dict = parse_markdown_table(table_text)
    return compute_percentage(rows_dict, 2014)


def cli():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    # Embedded table (would come from scenario in real pipeline)
    table_markdown = """
||2015|2014|2013|
|-|-|-|-|
|third-party aluminum shipments ( kmt )|1775|1964|1905|
|alcoa 2019s average realized price per metric ton of aluminum*|$ 3514|$ 3743|$ 3730|
|third-party sales|$ 6238|$ 7351|$ 7106|
|intersegment sales|125|185|178|
|total sales|$ 6363|$ 7536|$ 7284|
|atoi|$ 244|$ 245|$ 292|
"""

    answer = main(table_markdown)
    with open(args.output, 'w') as fh:
        fh.write(answer)


if __name__ == '__main__':
    cli()