import argparse
import re

# Scenario table as provided in the prompt
TABLE_STR = """
||first quarter|second quarter|third quarter|fourth quarter|
|-|-|-|-|-|
|2016|22% ( 22 % )|26% ( 26 % )|26% ( 26 % )|26% ( 26 % )|
|2015|22% ( 22 % )|25% ( 25 % )|26% ( 26 % )|27% ( 27 % )|
|2014|22% ( 22 % )|25% ( 25 % )|26% ( 26 % )|27% ( 27 % )|
"""

def extract_percentage(cell: str) -> float:
    """Extracts the first numeric percentage value from a table cell string."""
    match = re.search(r"(\d+(?:\.\d+)?)\s*%", cell)
    if match:
        return float(match.group(1))
    raise ValueError(f"No percentage found in cell: {cell}")


def compute_average_for_year(table_str: str, year: str = "2016") -> float:
    """Parses the markdown-style table string and computes the average percentage for the given year."""
    lines = [ln.strip() for ln in table_str.strip().splitlines() if ln.strip()]

    # Find the line that starts with the year (being careful with leading '|')
    target_line = None
    for ln in lines:
        if ln.lstrip().startswith(f"|{year}|"):
            target_line = ln
            break

    if target_line is None:
        raise ValueError(f"Year {year} not found in the table.")

    # Split the row into cells, ignoring the first empty element produced by leading '|'
    cells = target_line.split("|")[2:]  # [0] is empty before first '|', [1] is the year
    if len(cells) < 4:
        raise ValueError("Expected at least 4 quarterly cells in the table row.")

    percentages = [extract_percentage(cell) for cell in cells[:4]]
    return sum(percentages) / len(percentages)


def main():
    parser = argparse.ArgumentParser(description="Compute average quarterly revenue percentage for 2016.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    average_percentage = compute_average_for_year(TABLE_STR, year="2016")
    answer_str = f"{int(round(average_percentage))}%"  # The percentages are whole numbers in the table

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()