import argparse
import re

SCENARIO = r"""
|balance as of january 1|$ -42 ( 42 )|$ -40 ( 40 )|$ -39 ( 39 )|
|amounts charged to expense|-33 ( 33 )|-29 ( 29 )|-27 ( 27 )|
|amounts written off|34|30|29|
|recoveries of amounts written off|-4 ( 4 )|-3 ( 3 )|-3 ( 3 )|
|balance as of december 31|$ -45 ( 45 )|$ -42 ( 42 )|$ -40 ( 40 )|
"""

def extract_numbers(cell: str) -> float:
    """Extract the first signed integer or float appearing in the cell."""
    # remove commas, dollar signs and spaces around +/-, parentheses etc.
    # Convert accounting parentheses to negative sign first
    cell = cell.strip()
    # e.g. "$ -45 ( 45 )" -> "-45"
    # e.g. "-4 ( 4 )" -> "-4"
    # e.g. "$ 362" -> "362"
    # find a number with optional sign
    match = re.search(r"-?\d+\.?\d*", cell.replace(",", ""))
    if not match:
        raise ValueError(f"No numeric value found in cell: {cell}")
    return float(match.group())

def main(output_path: str):
    # locate the line containing "balance as of december 31"
    line = None
    for l in SCENARIO.splitlines():
        if "balance as of december 31" in l.lower():
            line = l
            break
    if line is None:
        raise ValueError("Target row not found in scenario.")
    # split by pipe and remove empty parts caused by leading/trailing pipe
    parts = [p for p in line.split("|") if p.strip()]
    # parts[0] should be the label, parts[1] value for 2018, parts[2] for 2017
    if len(parts) < 3:
        raise ValueError("Unexpected table format.")
    value_2018 = extract_numbers(parts[1])
    value_2017 = extract_numbers(parts[2])
    decrease = abs(value_2018 - value_2017)
    # For integer answers, convert to int if whole number
    if decrease.is_integer():
        answer = str(int(decrease))
    else:
        answer = str(decrease)
    with open(output_path, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    main(args.output)