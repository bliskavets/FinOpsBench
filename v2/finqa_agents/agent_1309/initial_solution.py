import argparse
import re
from pathlib import Path

TABLE = """
|net ipo proceeds|$ 19.1|
|march 2008 redemptions of class b and class c ( series i ) common stock|-13.4 ( 13.4 )|
|funding of escrow account|-3.0 ( 3.0 )|
|balance at september 30 2008|2.7|
|october 2008 redemptions of class c ( series ii ) and class c ( series iii ) common stock|-2.7 ( 2.7 )|
|balance of proceeds following october redemptions|$ 2014|
"""


def extract_numeric(value: str) -> float:
    """Extract the first float number (possibly negative) from a cell string."""
    # remove commas and dollar sign first
    cleaned = value.replace(",", "").replace("$", "")
    # pattern to capture -?digits.digits or digits.digits
    match = re.search(r"-?\d+\.\d+", cleaned)
    if match:
        return float(match.group())
    # pattern to capture integer
    match = re.search(r"-?\d+", cleaned)
    if match:
        return float(match.group())
    raise ValueError(f"No numeric value found in: {value}")


def parse_table(table_text: str):
    """Parse the simplified markdown table."""
    rows = {}
    for raw_line in table_text.strip().splitlines():
        line = raw_line.strip()
        if not line or line.startswith("|") is False:
            continue
        # split by pipe but ignore first and last empty due to leading/trailing | if exists.
        parts = [p.strip() for p in line.split("|") if p != ""]
        if len(parts) < 2:
            continue
        key, val = parts[0].lower(), parts[1]
        rows[key] = val
    return rows


def compute_portion(net_proceeds: float, escrow: float) -> str:
    portion = abs(escrow) / net_proceeds * 100
    # round to one decimal place
    rounded = round(portion, 1)
    return f"{rounded}%"


def main(output_path: str):
    rows = parse_table(TABLE)
    net_proceeds = extract_numeric(rows["net ipo proceeds"])
    escrow_use = extract_numeric(rows["funding of escrow account"])
    answer = compute_portion(net_proceeds, escrow_use)
    Path(output_path).write_text(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the portion of IPO proceeds used to fund escrow account.")
    parser.add_argument("--output", required=True, help="Path to output file to write the answer")
    args = parser.parse_args()
    main(args.output)
