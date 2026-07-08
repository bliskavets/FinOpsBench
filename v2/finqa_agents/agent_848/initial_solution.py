import argparse
import re

TABLE_STR = """|in billions of dollars|2008|2007|2006|
|-|-|-|-|
|proceeds from new securitizations|$ 1.2|$ 10.5|2014|
|cash flows received on retained interests and other net cash flows|0.5|2014|2014|"""


def extract_number(cell: str) -> float:
    """Extract a float from a markdown-table cell (removes $ , commas & spaces)."""
    cleaned = re.sub(r"[^0-9.\-]", "", cell)
    if cleaned == "":
        raise ValueError(f"Cannot parse numeric value from cell: '{cell}'")
    return float(cleaned)


def parse_table(table_md: str):
    """Parse the small markdown table into a list-of-dicts representation."""
    lines = [ln.strip() for ln in table_md.strip().split("\n") if ln.strip()]

    # First line: header, second line: separator (|-|-|…) -> skip separator
    header_parts = lines[0].split("|")[1:-1]  # drop leading/trailing empties
    data_lines = [ln for ln in lines[2:]]  # skip header & separator

    rows = {}
    for ln in data_lines:
        parts = [p.strip() for p in ln.split("|")[1:-1]]
        if not parts:
            continue
        row_key = parts[0].lower()
        # header_parts[0] is the descriptor column, so align header_parts[1:] with parts[1:]
        rows[row_key] = {
            col.strip(): parts[i + 1] for i, col in enumerate(header_parts[1:])
        }
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Output file path")
    args = parser.parse_args()

    rows = parse_table(TABLE_STR)

    target = "proceeds from new securitizations"
    if target not in rows:
        raise KeyError(f"Row '{target}' not found in table")

    row = rows[target]
    val_2008 = extract_number(row["2008"])
    val_2007 = extract_number(row["2007"])
    difference = round(val_2008 - val_2007, 1)  # one-decimal precision

    with open(args.output, "w") as f:
        f.write(str(difference))


if __name__ == "__main__":
    main()