import argparse
import re

TABLE_STR = """
||smart plans and other consumer membership|other commercial membership|commercial medical membership|
|-|-|-|-|
|fully-insured|327900|1480700|1808600|
|aso|236800|1406200|1643000|
|total commercial medical|564700|2886900|3451600|
""".strip()


def parse_table(table_str: str):
    """Parse the markdown-style table into a dictionary.

    The function returns a mapping of the form:
        (row_name_lower, column_name_lower) -> int_value
    """
    # Split lines and drop completely empty ones
    lines = [l.rstrip() for l in table_str.splitlines() if l.strip()]

    # ------------------------------------------------------------------
    # 1️⃣  Extract column headers
    # ------------------------------------------------------------------
    header_line = lines[0]
    # Remove the leading & trailing pipe so that split keeps empty tokens
    header_cells = header_line.strip("|").split("|")
    # The very first cell is intentionally empty (row header placeholder).
    # We therefore keep *all* non-empty cells that follow as column headers.
    headers = [h.strip().lower() for h in header_cells if h.strip()]

    # ------------------------------------------------------------------
    # 2️⃣  Extract data rows
    # ------------------------------------------------------------------
    data = {}
    for line in lines[2:]:  # skip header and the separator (|-|-...|)
        row_cells = line.strip("|").split("|")
        # First non-empty cell is the row name
        row_parts = [c.strip() for c in row_cells]
        if not any(row_parts):
            continue
        row_name = row_parts[0].lower()
        numeric_values = [int(re.sub(r"[^0-9]", "", val)) for val in row_parts[1:]]
        for col_name, value in zip(headers, numeric_values):
            data[(row_name, col_name)] = value
    return data


def compute_percentage(data: dict) -> float:
    """Compute percentage of fully-insured smart-plan members."""
    fully_insured = data[("fully-insured", "smart plans and other consumer membership")]
    total = data[("total commercial medical", "smart plans and other consumer membership")]
    percentage = (fully_insured / total) * 100
    return round(percentage, 2)


def main():
    parser = argparse.ArgumentParser(
        description="Compute percentage of fully-insured members within smart plans and other consumer membership.")
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    data = parse_table(TABLE_STR)
    percent = compute_percentage(data)
    answer = f"{percent}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
