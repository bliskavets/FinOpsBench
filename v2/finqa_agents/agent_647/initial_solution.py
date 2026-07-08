import argparse
import re

# The scenario text including the table. In a real use-case this would be provided
# in a separate file or via STDIN, but for the purpose of the synthetic
# environment we embed it here so the script can reason over it.
SCENARIO_TEXT = """
|in millions|2015|2016|2017|2018|2019|thereafter|
|-|-|-|-|-|-|-|
|maturities of long-term debt ( a )|$ 742|$ 543|$ 71|$ 1229|$ 605|$ 6184|
|debt obligations with right of offset ( b )|2014|5202|2014|2014|2014|2014|
|lease obligations|142|106|84|63|45|91|
|purchase obligations ( c )|3266|761|583|463|422|1690|
|total ( d )|$ 4150|$ 6612|$ 738|$ 1755|$ 1072|$ 7965|
"""


def _extract_numeric(cell: str) -> float:
    """Convert a table cell to a float by stripping out any characters which
    are not part of a number (including commas, dollar signs, etc.)."""
    cleaned = re.sub(r"[^0-9.\-]", "", cell)
    return float(cleaned) if cleaned else 0.0


def parse_table(text: str):
    """Parse the markdown table and return two numbers:
    1. The 2015 purchase obligations figure
    2. The 2015 total contractual obligations figure"""
    purchase_2015 = None
    total_2015 = None

    # Split into lines that look like table rows
    for line in text.splitlines():
        if line.startswith("|"):  # crude filter for table rows
            cells = [c.strip() for c in line.strip().split("|")][1:-1]  # drop empty leading/trailing
            if not cells:
                continue
            row_header = cells[0].lower()

            # Identify purchase obligations row
            if row_header.startswith("purchase obligations"):
                purchase_2015 = _extract_numeric(cells[1])  # 2015 column is the first after header

            # Identify total row
            elif row_header.startswith("total"):
                total_2015 = _extract_numeric(cells[1])

    if purchase_2015 is None or total_2015 is None:
        raise ValueError("Failed to parse necessary figures from the table.")

    return purchase_2015, total_2015


def compute_percentage(purchase: float, total: float) -> int:
    """Compute the rounded percentage of purchase over total."""
    if total == 0:
        raise ZeroDivisionError("Total contractual obligations for 2015 is zero, cannot compute percentage.")
    percentage = round((purchase / total) * 100)
    return int(percentage)


def main():
    parser = argparse.ArgumentParser(description="Compute percentage of purchase obligations for 2015.")
    parser.add_argument("--output", required=True, help="File to save the answer in.")
    args = parser.parse_args()

    purchase_2015, total_2015 = parse_table(SCENARIO_TEXT)
    percentage = compute_percentage(purchase_2015, total_2015)
    answer = f"{percentage}%"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()