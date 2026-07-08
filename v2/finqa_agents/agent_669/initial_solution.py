import argparse
import re
import json

TABLE_STR = """
||amount ( in millions )|
|-|-|
|2016 net revenue|$ 6179|
|retail electric price|91|
|regulatory credit resulting from reduction of thefederal corporate income tax rate|56|
|grand gulf recovery|27|
|louisiana act 55 financing savings obligation|17|
|volume/weather|-61 ( 61 )|
|other|9|
|2017 net revenue|$ 6318|
"""


def extract_number(value_str: str) -> float:
    """Extracts a float number from a table cell string like "$ 6,179" or "91"."""
    # Remove dollar signs, commas, parentheses, and extra spaces
    cleaned = re.sub(r"[^0-9.\-]", "", value_str)
    if cleaned == "":
        raise ValueError(f"Cannot extract number from: {value_str}")
    return float(cleaned)


def get_net_revenues(table_str: str):
    """Parses the Markdown-like table and returns 2016 and 2017 net revenue numbers."""
    year_2016 = None
    year_2017 = None

    # Split the table into rows delimited by '\n|'
    rows = re.split(r"\n\|", table_str.strip())
    for row in rows:
        # Each row still starts with '|' except maybe the first
        if not row.startswith("|"):
            row = "|" + row
        cols = row.strip().split("|")
        # cols[1] is the description, cols[2] the value according to the table structure
        if len(cols) < 3:
            continue
        description = cols[1].strip().lower()
        value = cols[2].strip()
        if description.startswith("2016 net revenue"):
            year_2016 = extract_number(value)
        elif description.startswith("2017 net revenue"):
            year_2017 = extract_number(value)

    if year_2016 is None or year_2017 is None:
        raise ValueError("Failed to locate net revenue values in the table.")
    return year_2016, year_2017


def compute_percent_change(old: float, new: float) -> float:
    """Computes percentage change from old to new."""
    return (new - old) / old * 100.0


def main():
    parser = argparse.ArgumentParser(description="Compute percent change in net revenue from 2016 to 2017.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    rev_2016, rev_2017 = get_net_revenues(TABLE_STR)
    percent_change = compute_percent_change(rev_2016, rev_2017)

    # Round to one decimal place as in the expected answer
    answer = f"{percent_change:.1f}%"

    # Write answer to the specified output file
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
