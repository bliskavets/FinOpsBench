import argparse
import re

SCENARIO_TABLE = """
|year ended december 31 , ( in millions )|year ended december 31 , 2003|year ended december 31 , 2002|change|
|-|-|-|-|
|treasury services|$ 1927|$ 1818|6% ( 6 % )|
|investor services|1449|1513|-4 ( 4 )|
|institutional trust services ( a )|928|864|7|
|other ( a ) ( b )|-312 ( 312 )|-303 ( 303 )|-3 ( 3 )|
|total treasury & securities services|$ 3992|$ 3892|3% ( 3 % )|
"""


def extract_number(cell: str) -> float:
    """Extracts a float number from a cell like "$ 1,927" or "1927"."""
    # Remove anything that is not a digit or a dot
    cleaned = re.sub(r"[^0-9.]+", "", cell)
    if cleaned == "":
        raise ValueError(f"Could not extract number from cell: {cell}")
    return float(cleaned)


def parse_table(table_markdown: str):
    """Parses the markdown table and returns a dict of {row_name: value_2003}."""
    lines = [line.strip() for line in table_markdown.strip().splitlines() if line.strip()]
    # Data rows start after the separator line (index 2)
    data_rows = lines[2:]
    result = {}
    for row in data_rows:
        parts = [p.strip() for p in row.split('|')[1:-1]]  # discard first and last empty split
        if len(parts) < 2:
            continue
        label, value_2003 = parts[0].lower(), parts[1]
        result[label] = extract_number(value_2003)
    return result


def compute_percentage(part: float, whole: float) -> str:
    percentage = round(part / whole * 100, 1)
    # Ensure one decimal place as in sample answer (48.3%)
    return f"{percentage}%"


def main(output_path: str):
    data = parse_table(SCENARIO_TABLE)
    treasury_services = data.get('treasury services')
    total_tss = data.get('total treasury & securities services')
    if treasury_services is None or total_tss is None:
        raise KeyError("Required rows not found in table.")
    answer = compute_percentage(treasury_services, total_tss)
    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()
    main(args.output)
