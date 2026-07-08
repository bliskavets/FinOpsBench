import argparse
import re

TABLE_STR = """
||december 282013|december 292012|
|-|-|-|
|inventories at fifo net|$ 2424795|$ 2182419|
|adjustments to state inventories at lifo|131762|126190|
|inventories at lifo net|$ 2556557|$ 2308609|
"""

def extract_number(cell: str) -> int:
    """Convert a table cell that may contain commas, dollar sign, etc. to int"""
    # remove $ , commas and spaces
    cleaned = re.sub(r"[\$, ]", "", cell)
    if cleaned == "":
        return 0
    return int(cleaned)


def parse_table(table_str: str):
    # split into rows beginning with '|'
    rows = [row for row in table_str.strip().split('\n') if row.startswith('|')]
    header = rows[0].split('|')[2:]  # skip the empty leading and the first empty col
    data_rows = {}
    for row in rows[2:]:  # skip header and delimiter
        parts = row.strip('|').split('|')  # remove outer pipes then split
        key = parts[0].strip().lower()
        values = [p.strip() for p in parts[1:]]
        data_rows[key] = values
    return data_rows


def compute_percentage_increase():
    data = parse_table(TABLE_STR)
    fifo_2013 = extract_number(data['inventories at fifo net'][0])
    lifo_2013 = extract_number(data['inventories at lifo net'][0])
    if fifo_2013 == 0:
        raise ValueError("FIFO value for 2013 is zero, cannot compute percentage.")
    increase = (lifo_2013 - fifo_2013) / fifo_2013 * 100
    # round to one decimal as in expected answer
    return f"{increase:.1f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    answer = compute_percentage_increase()

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    main()