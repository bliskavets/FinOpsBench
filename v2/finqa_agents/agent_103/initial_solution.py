import argparse
import re

SCENARIO = """
item 2 : properties information concerning applied 2019s properties is set forth below: .

----
Table:

|( square feet in thousands )|united states|other countries|total|
|-|-|-|-|
|owned|4530|2417|6947|
|leased|1037|1341|2378|
|total|5567|3758|9325|
----

because of the interrelation of applied 2019s operations , properties within a country may be shared by the segments operating within that country .
... (rest of scenario omitted for brevity)
"""


def extract_markdown_table(text: str):
    """Extracts markdown table from scenario and returns list of rows (each row list of cells)."""
    # Find segment between first line that starts with | and a line that doesn't.
    lines = text.splitlines()
    table_lines = []
    in_table = False
    for ln in lines:
        if ln.strip().startswith('|'):
            in_table = True
            table_lines.append(ln.strip())
        elif in_table and not ln.strip().startswith('|'):
            break
    if not table_lines:
        raise ValueError("Markdown table not found in text")
    # Remove separator line (like |-|)
    cleaned = [l for l in table_lines if not re.match(r'^\|\s*-+\s*', l)]
    rows = []
    for l in cleaned:
        # split by '|' but ignore first and last empty due to leading/trailing pipe
        parts = [p.strip() for p in l.strip('|').split('|')]
        rows.append(parts)
    return rows


def compute_us_property_percentage(rows):
    """Given parsed rows returns percentage (float) of property in US from total."""
    # Identify header row to map column indices
    header = rows[0]
    try:
        us_idx = header.index('united states')
        total_idx = header.index('total')
    except ValueError:
        raise ValueError("Required columns not found in header")
    # Find row labeled 'total' (case-insensitive)
    total_row = None
    for r in rows[1:]:
        if r[0].strip().lower() == 'total':
            total_row = r
            break
    if total_row is None:
        raise ValueError("Total row not found in table")
    us_val = float(total_row[us_idx])
    world_val = float(total_row[total_idx])
    percentage = round(us_val / world_val * 100, 1)
    return percentage


def main(output_path):
    rows = extract_markdown_table(SCENARIO)
    pct = compute_us_property_percentage(rows)
    answer = f"{pct}%"
    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()
    main(args.output)
