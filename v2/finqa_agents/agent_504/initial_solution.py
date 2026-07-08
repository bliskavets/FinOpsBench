import re
import argparse
import json

def extract_number(line):
    """Extract the first number (which may contain commas) from a line."""
    # Remove $ and parentheses and spaces
    line = line.replace("$", "").replace(",", "").replace("(", "-").replace(")", "")
    # find first occurrence of number (possibly with sign and decimals)
    match = re.search(r"[-]?\d+\.??\d*", line)
    if match:
        return float(match.group())
    else:
        raise ValueError(f"No numeric value found in line: {line}")


def main():
    parser = argparse.ArgumentParser(description="Compute total real estate investments as a percentage of total assets acquired.")
    parser.add_argument("--output", required=True, help="Output file to write the answer")
    args = parser.parse_args()

    # The table extracted from the scenario (kept as raw multi-line string)
    table_str = """
|operating rental properties|$ 602011|
|-|-|
|undeveloped land|154300|
|total real estate investments|756311|
|other assets|10478|
|lease related intangible assets|86047|
|goodwill|14722|
|total assets acquired|867558|
|debt assumed|-148527 ( 148527 )|
|other liabilities assumed|-5829 ( 5829 )|
|purchase price net of assumed liabilities|$ 713202|
"""

    # Normalize and split into lines
    lines = [l.strip() for l in table_str.strip().split('\n') if l.strip()]

    total_real_estate_investments = None
    total_assets_acquired = None

    for line in lines:
        if line.lower().startswith("|total real estate investments"):
            total_real_estate_investments = extract_number(line)
        elif line.lower().startswith("|total assets acquired"):
            total_assets_acquired = extract_number(line)

    if total_real_estate_investments is None or total_assets_acquired is None:
        raise ValueError("Required fields were not found in the table.")

    # Compute the percentage
    percentage = (total_real_estate_investments / total_assets_acquired) * 100

    # round to one decimal as in the provided correct answer (87.2%)
    percentage_rounded = round(percentage, 1)

    answer = f"{percentage_rounded}%"

    # write to output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()