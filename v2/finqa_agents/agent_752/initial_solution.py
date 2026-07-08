import re
import argparse
from typing import Dict

def extract_first_number(cell: str) -> float:
    """Return the first signed floating-point number found in *cell*."""
    match = re.search(r"[-]?\d+\.\d+", cell.replace(",", ""))
    if not match:
        raise ValueError(f"No numeric value with decimal part found in cell: {cell}")
    return float(match.group())


def parse_table(raw_table: str) -> Dict[str, float]:
    """Parse markdown table and return cash-flow line items for 2016.

    Only rows starting with the phrase "net cash" are relevant; the header row
    is ignored automatically.
    """
    rows = [ln for ln in raw_table.strip().splitlines() if ln.startswith("|") and not ln.startswith("|-")]

    cash_2016: Dict[str, float] = {}
    for row in rows:
        # Split columns (first element after splitting is empty because of leading '|')
        parts = [col.strip() for col in row.rstrip("|").split("|")[1:]]
        description = parts[0]
        # Skip header (blank description) or any non-cash rows, just to be safe
        if not description or not description.lower().startswith("net cash"):
            continue
        val_2016 = parts[1]
        cash_2016[description.lower()] = extract_first_number(val_2016)
    return cash_2016


def main(output_path: str):
    raw_table = """
    | |2016|2015|2014|
    |-|-|-|-|
    |net cash provided by operating activities|$ 1847.8|$ 1679.7|$ 1529.8|
    |net cash used in investing activities|-961.2 ( 961.2 )|-1482.8 ( 1482.8 )|-959.8 ( 959.8 )|
    |net cash used in financing activities|-851.2 ( 851.2 )|-239.7 ( 239.7 )|-708.1 ( 708.1 )|
    """

    cf_2016 = parse_table(raw_table)

    net_change = (
        cf_2016["net cash provided by operating activities"]
        + cf_2016["net cash used in investing activities"]
        + cf_2016["net cash used in financing activities"]
    )

    # Question asks: "in millions" – keep one decimal place as per example
    answer = f"{net_change:.1f}".rstrip("0").rstrip(".")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    main(args.output)
