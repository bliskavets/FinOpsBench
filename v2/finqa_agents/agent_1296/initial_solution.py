import argparse
import re

SCENARIO_TABLE = """
|as of december 31 2011 ( in millions )|payments due by period total|payments due by period less than 1 year|payments due by period 1-3 years|payments due by period 4-5 years|payments due by period over 5 years|
|-|-|-|-|-|-|
|long-term debt ( 1 )|$ 9276|$ 1973|$ 1169|$ 1944|$ 4190|
|operating leases|1129|237|389|228|275|
|capital lease obligations|989|68|136|138|647|
|total contractual cash obligations|$ 11394|$ 2278|$ 1694|$ 2310|$ 5112|
"""


def parse_number(cell: str) -> float:
    """Convert a table cell like '$ 9,276' or '9276' to float."""
    # Remove dollar sign, commas, spaces
    cleaned = re.sub(r"[^0-9.\-]", "", cell)
    if cleaned == "":
        return 0.0
    return float(cleaned)


def extract_long_term_debt_values(table_markdown: str):
    """Return tuple(total, less_than_1) for long-term debt row."""
    # Split table into lines, skip header lines (those starting with |-) second line of separators
    lines = [l.strip() for l in table_markdown.strip().split("\n") if l.strip()]
    # The third line onward are data rows. Iterate to find long-term debt row.
    for line in lines:
        # data rows start with |
        if not line.startswith("|"):
            continue
        # split cells
        cells = [c.strip() for c in line.strip("|").split("|")]
        if not cells:
            continue
        if cells[0].lower().startswith("long-term debt"):
            # total is idx1, less than 1 year is idx2
            total_cell = cells[1]
            less1_cell = cells[2]
            total = parse_number(total_cell)
            less1 = parse_number(less1_cell)
            return total, less1
    raise ValueError("Long-term debt row not found")


def compute_percentage(part: float, whole: float) -> str:
    if whole == 0:
        return "0%"
    percent = (part / whole) * 100
    # round to one decimal place as per answer format
    return f"{percent:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute percent of long-term debt due in less than 1 year for 2011.")
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    total, due_lt1 = extract_long_term_debt_values(SCENARIO_TABLE)
    answer = compute_percentage(due_lt1, total)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
