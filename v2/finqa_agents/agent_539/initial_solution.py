import argparse
import re
import sys

SCENARIO_WITH_TABLE = """
|( dollars in millions )|years ended december 31 , 2012|years ended december 31 , 2011|years ended december 31 , 2010|
|-|-|-|-|
|case reserves reported by ceding companies|$ 138.4|$ 145.6|$ 135.4|
|additional case reserves established by the company ( assumed reinsurance ) ( 1 )|90.6|102.9|116.1|
|case reserves established by the company ( direct insurance )|36.7|40.6|38.9|
|incurred but not reported reserves|177.1|210.9|264.4|
|gross reserves|442.8|499.9|554.8|
|reinsurance receivable|-17.1 ( 17.1 )|-19.8 ( 19.8 )|-21.9 ( 21.9 )|
|net reserves|$ 425.7|$ 480.2|$ 532.9|
"""

def _extract_numeric(value: str) -> float:
    """Convert a cell value like '$ 480.2' or '210.9' into a float 480.2 or 210.9"""
    # Remove everything that is not digit, dot or minus sign
    cleaned = re.sub(r"[^0-9\.-]", "", value)
    if cleaned == "":
        raise ValueError(f"Unable to extract number from: {value}")
    return float(cleaned)


def parse_table(raw_text: str):
    """Parse the markdown style table and return a dictionary: {row_header: [2012,2011,2010]}"""
    rows = {}
    for line in raw_text.splitlines():
        line = line.strip()
        if not line.startswith("|") or line.startswith("|-"):
            continue  # skip non-data rows
        # split but ignore first empty before first pipe
        parts = line.split("|")[1:-1]  # last is '' because trailing |
        if len(parts) < 4:
            continue  # header or malformed
        header = parts[0].strip().lower()
        vals = [p.strip() for p in parts[1:4]]
        rows[header] = vals
    return rows


def compute_percentage(rows):
    incurred_2011_str = rows["incurred but not reported reserves"][1]
    net_reserves_2011_str = rows["net reserves"][1]
    incurred_2011 = _extract_numeric(incurred_2011_str)
    net_2011 = _extract_numeric(net_reserves_2011_str)
    percent = incurred_2011 / net_2011 * 100
    # round to one decimal to match formatting like 43.9%
    return f"{percent:.1f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    rows = parse_table(SCENARIO_WITH_TABLE)
    answer = compute_percentage(rows)

    # write answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
