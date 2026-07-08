import argparse
import re

scenario_text = """
floating rate due december 15 2015|$ 500
|-|-|
floating rate due december 15 2016|350
|1.20% ( 1.20 % ) due december 15 2016 ( 1 )|650
|2.25% ( 2.25 % ) due december 15 2018|750
|discount and issuance costs|-2 ( 2 )
|net proceeds|$ 2248
"""

def extract_amount(value_str: str) -> float:
    """Convert a cell value such as "$ 500" or "350" or "$ 2,248" into a float."""
    # Remove dollar signs, commas, parentheses and extra spaces
    clean = re.sub(r"[\$,()]", "", value_str)
    clean = clean.replace(" ", "")
    # Handle empty strings just in case
    return float(clean) if clean else 0.0

def parse_table(text: str):
    """Parses pipe-separated rows from the text and returns a list of (label, amount)."""
    rows = []
    for line in text.splitlines():
        if "|" not in line:
            continue
        # We consider only lines that contain exactly one pipe (delimiter between two columns)
        parts = line.split("|")
        if len(parts) < 2:
            continue
        label = parts[0].strip()
        amount_str = parts[1].strip()
        if not label or label == "-":
            continue  # skip separator or malformed rows
        rows.append((label.lower(), amount_str))
    return rows

def compute_ratio():
    rows = parse_table(scenario_text)
    amount_2015 = amount_2016 = None
    for label, amount_str in rows:
        if "floating rate due december 15 2015" in label:
            amount_2015 = extract_amount(amount_str)
        elif "floating rate due december 15 2016" in label:
            amount_2016 = extract_amount(amount_str)
    if amount_2015 is None or amount_2016 is None:
        raise ValueError("Required amounts not found in the table.")
    ratio = amount_2015 / amount_2016
    # Round to two decimals as in the expected answer
    return f"{ratio:.2f}"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()
    answer = compute_ratio()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()