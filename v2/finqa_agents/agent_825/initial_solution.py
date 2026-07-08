import argparse
import re

TABLE_TEXT = """
|( in millions )|payments due by period total|payments due by period fiscal 2020|payments due by period fiscal 2021and 2022|payments due by period fiscal 2023and 2024|payments due by period thereafter|
|-|-|-|-|-|-|
|long-term debt including current portionexcluding capital lease obligations ( 1 )|$ 9714.1|$ 550.8|$ 939.8|$ 2494.3|$ 5729.2|
|operating lease obligations ( 2 )|930.4|214.3|316.4|193.6|206.1|
|capital lease obligations ( 3 )|168.9|6.4|8.7|2.9|150.9|
|purchase obligations and other ( 4 ) ( 5 ) ( 6 )|2293.5|1607.0|292.5|206.7|187.3|
|total|$ 13106.9|$ 2378.5|$ 1557.4|$ 2897.5|$ 6273.5|
"""


def parse_value(cell: str) -> float:
    """Convert a table cell to float, stripping $ , commas and spaces"""
    cell = cell.strip()
    # Remove parentheses, dollar signs, commas, and spaces
    cell = re.sub(r"[,$]", "", cell)
    return float(cell)


def compute_percentage():
    # Split table into lines that actually contain cells (start and end with |)
    lines = [line for line in TABLE_TEXT.split("\n") if line.strip().startswith("|")]
    # The first meaningful row (after header and separators) is index 2
    # We will locate the row that starts with '|long-term debt'
    target_row = None
    for line in lines:
        if line.lower().startswith("|long-term debt"):
            target_row = line
            break
    if target_row is None:
        raise ValueError("Long-term debt row not found in the table text.")

    # Split cells: the row is pipe-delimited. Remove first and last empty after split.
    cells = [c for c in target_row.split("|")[1:-1]]

    # According to header: 0: description, 1: total, 2: fiscal 2020, 3: 2021&2022, 4: 2023&2024, 5: thereafter
    total_value = parse_value(cells[1])
    thereafter_value = parse_value(cells[5])

    percent = thereafter_value / total_value * 100
    # Round to two decimal places to match expected format
    return round(percent, 2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    answer = compute_percentage()
    with open(args.output, "w") as f_out:
        # Ensure format with two decimal places
        f_out.write(f"{answer:.2f}%")


if __name__ == "__main__":
    main()