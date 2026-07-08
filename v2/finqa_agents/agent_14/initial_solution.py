import argparse, re, math, json, sys

def parse_table(table_text):
    """
    Very small markdown table parser.
    Returns list of rows (list of cells) and header row separately.
    """
    rows = []
    header = None
    for line in table_text.splitlines():
        line = line.strip()
        if not line.startswith('|'):  # skip non-table lines
            continue
        # Skip separator rows (those that are made of dashes and pipes)
        if set(line.replace('|', '').strip()) <= {'-', ':'}:
            continue
        cells = [c.strip() for c in line.strip('|').split('|')]
        if header is None:
            header = cells
        else:
            rows.append(cells)
    return header, rows


def clean_number(s):
    """Convert a string like "$ 1,947" or "2165" to float (millions)."""
    s = s.replace('$', '').replace(',', '').replace(' ', '')
    try:
        return float(s)
    except ValueError:
        # Sometimes the cell may be empty or non-numeric
        return None


def compute_percentage(table_text, target_row_name, total_row_name, year_label):
    header, rows = parse_table(table_text)
    try:
        year_index = header.index(year_label)
    except ValueError:
        raise ValueError(f"Year label '{year_label}' not found in header")

    def find_value(row_name):
        for r in rows:
            if r[0].strip().lower() == row_name.lower():
                return clean_number(r[year_index])
        raise ValueError(f"Row '{row_name}' not found in table")

    part_value = find_value(target_row_name)
    total_value = find_value(total_row_name)
    if total_value == 0:
        raise ZeroDivisionError("Total value is zero, cannot compute percentage")
    percent = (part_value / total_value) * 100
    return percent


def main(output_path):
    scenario_table = """
|$ in millions|year ended december 2014|year ended december 2013|year ended december 2012|
|-|-|-|-|
|equity securities|$ 3813|$ 3930|$ 2800|
|debt securities and loans|2165|1947|1850|
|other1|847|1141|1241|
|total net revenues|6825|7018|5891|
|operating expenses|2819|2686|2668|
|pre-tax earnings|$ 4006|$ 4332|$ 3223|
"""
    percent = compute_percentage(
        scenario_table,
        target_row_name="debt securities and loans",
        total_row_name="total net revenues",
        year_label="year ended december 2013",
    )
    # Round to nearest whole percent as per the provided answer format
    answer = f"{round(percent)}%"
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute answer for finance scenario.")
    parser.add_argument("--output", required=True, help="Path to file where answer will be written")
    args = parser.parse_args()
    main(args.output)
