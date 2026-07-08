import argparse
import re

# Scenario description and table as provided (we only need the table for the calculation)
TABLE_STR = """|in millions|impairment charge|fair value as of nov . 25 2018|
|-|-|-|
|progresso|$ 132.1|$ 330.0|
|food should taste good|45.1|-|
|mountain high|15.4|-|
|total|$ 192.6|$ 330.0|"""


def extract_impairment_charges(table_markdown: str) -> float:
    """Parse the markdown table and sum the impairment charges."""
    total = 0.0
    # Split into lines skipping header separators
    lines = [ln.strip() for ln in table_markdown.strip().split("\n")]
    # data lines start after the header (3rd line onward)
    data_lines = [ln for ln in lines if ln and not ln.startswith('|-') and 'in millions' not in ln]
    # Regex to capture the second column
    pattern = re.compile(r"\|([^|]+)\|([^|]+)\|([^|]+)\|")
    for ln in data_lines:
        m = pattern.match(ln)
        if not m:
            continue
        name, impairment_str, _ = m.groups()
        impairment_str = impairment_str.strip()
        # ignore total row to avoid double counting
        if name.strip().lower() == 'total':
            continue
        # Remove dollar signs and commas
        impairment_str = impairment_str.replace('$', '').replace(',', '').strip()
        # Skip if the value is a dash
        if impairment_str == '-' or impairment_str == '':
            continue
        try:
            total += float(impairment_str)
        except ValueError:
            # If parsing fails, ignore that entry
            pass
    return total


def main(output_path: str):
    reduction = extract_impairment_charges(TABLE_STR)
    # Format as needed (the answer in the example has one decimal place)
    answer = f"{reduction}"
    # Write answer
    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute net income reduction due to impairment charges.")
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()
    main(args.output)
