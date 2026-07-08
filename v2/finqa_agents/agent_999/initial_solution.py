import argparse
import re

TABLE_STR = """
|plan category|number of securities to be issued upon exercise of outstanding options warrants and rights ( 1 ) ( a ) ( b )|weighted-average exercise price of outstanding optionswarrants and rights ( 2 )|number of securities remaining available for future issuance under equity compensation plans ( excluding securitiesreflected in column ( a ) ) ( c )|
|-|-|-|-|
|equity compensation plans approved by security holders|2956907|$ 35.01|2786760|
|equity compensation plans not approved by security holders ( 3 )|2014|2014|2014|
|total|2956907|$ 35.01|2786760|
"""


def parse_int(cell: str) -> int:
    """Extract an integer from a table cell, ignoring any non-digit characters."""
    digits = re.findall(r"\d+", cell)
    return int("".join(digits)) if digits else 0


def extract_numbers(table_markdown: str):
    """Return outstanding and remaining numbers for the approved equity compensation plan."""
    rows = [line for line in table_markdown.splitlines() if line.startswith("|")]

    for row in rows:
        # Skip separator row
        if row.startswith("|-"):
            continue
        # Remove leading and trailing pipes and split
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        if not cells:
            continue
        category = cells[0].lower()
        if category.startswith("equity compensation plans approved by security holders"):
            # Column indices: 1 -> outstanding, 3 -> remaining
            outstanding = parse_int(cells[1])
            remaining = parse_int(cells[3])
            return outstanding, remaining
    raise ValueError("Approved plan row not found in table")


def compute_remaining_portion(outstanding: int, remaining: int) -> str:
    """Compute the remaining portion as a percentage string with one decimal place."""
    total = outstanding + remaining
    if total == 0:
        return "0%"
    portion = remaining / total * 100
    # round to one decimal place as in the expected answer (48.5%)
    return f"{portion:.1f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    outstanding, remaining = extract_numbers(TABLE_STR)
    answer = compute_remaining_portion(outstanding, remaining)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()