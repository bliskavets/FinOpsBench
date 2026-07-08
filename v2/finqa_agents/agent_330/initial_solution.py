import argparse
import re

scenario_table = """
||2003|2002|2001|
|-|-|-|-|
|statutory tax rate|35.0% ( 35.0 % )|35.0% ( 35.0 % )|35.0% ( 35.0 % )|
|effects of foreign operations ( a )|-0.4 ( 0.4 )|5.6|-0.7 ( 0.7 )|
|state and local income taxes after federal income tax effects|2.2|3.9|3.0|
|other federal tax effects|-0.2 ( 0.2 )|-2.4 ( 2.4 )|-0.2 ( 0.2 )|
|effective tax rate|36.6% ( 36.6 % )|42.1% ( 42.1 % )|37.1% ( 37.1 % )|
"""


def extract_first_number(text: str) -> float:
    """Extract the first floating-point number (with optional sign) from a string."""
    match = re.search(r"[-+]?\d*\.\d+|[-+]?\d+", text)
    if not match:
        raise ValueError(f"No numeric value found in '{text}'.")
    return float(match.group())


def get_effective_tax_rates(table_text: str):
    """Return a dict mapping year -> effective tax rate (float)."""
    rates = {}
    for line in table_text.splitlines():
        line = line.strip()
        # Interested in the line that starts with a single '|' followed by the label
        if line.startswith('|effective tax rate'):
            # The format is |effective tax rate|val_2003|val_2002|val_2001|
            cells = [c.strip() for c in line.strip('|').split('|')]
            # cells[0] is the label, then values per year
            years = [2003, 2002, 2001]
            for year, cell in zip(years, cells[1:4]):
                rates[year] = extract_first_number(cell)
            break
    if not rates:
        raise ValueError("Effective tax rate row not found in the provided table.")
    return rates


def main(output_path: str):
    rates = get_effective_tax_rates(scenario_table)
    diff = rates[2003] - rates[2002]  # decrease will be negative if 2003 < 2002
    # Format with one decimal place and sign as in the expected answer
    # If diff is -5.5 we want '-5.5%'
    formatted = f"{diff:+.1f}%".replace('+', '')  # remove leading + if positive
    with open(output_path, 'w') as f:
        f.write(formatted)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute change in effective tax rate from 2002 to 2003.")
    parser.add_argument('--output', required=True, help='Path to write the answer.')
    args = parser.parse_args()
    main(args.output)