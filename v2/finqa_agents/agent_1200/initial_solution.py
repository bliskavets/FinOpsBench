import argparse
import re
import sys

def parse_number(value_str: str) -> float:
    """Convert a string like "$ 195" or "28" into a float (in millions)."""
    # Remove dollar signs, commas, spaces and any non-numeric characters (keep dots)
    cleaned = re.sub(r"[^0-9.]+", "", value_str)
    if cleaned == "":
        raise ValueError(f"Cannot parse numeric value from '{value_str}'")
    return float(cleaned)


def extract_values(table_text: str):
    """Extract Total Assets Acquired and Total Liabilities Assumed from table text."""
    total_assets = None
    total_liabilities = None

    for line in table_text.splitlines():
        # Each meaningful line looks like: |total assets acquired|$ 195|
        parts = [part.strip().lower() for part in line.split('|') if part.strip()]
        if len(parts) != 2:
            continue
        label, value = parts
        if label == 'total assets acquired':
            total_assets = parse_number(value)
        elif label == 'total liabilities assumed':
            total_liabilities = parse_number(value)

    if total_assets is None or total_liabilities is None:
        raise ValueError("Failed to locate required values in the table text.")
    return total_assets, total_liabilities


def compute_leverage_ratio(total_liabilities: float, total_assets: float) -> float:
    """Return the debt-to-assets leverage ratio rounded to three decimals."""
    if total_assets == 0:
        raise ZeroDivisionError("Total assets cannot be zero when computing leverage ratio.")
    ratio = total_liabilities / total_assets
    # Round to three decimals as in the expected answer (0.436)
    return round(ratio, 3)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='File to write the answer to')
    args = parser.parse_args()

    # The ElderTrust acquisition table from the scenario (in millions)
    table_text = """
|real estate investments|$ 162|
|cash and cash equivalents|28|
|other assets|5|
|total assets acquired|$ 195|
|notes payable and other debt|83|
|accounts payable and other accrued liabilities|2|
|total liabilities assumed|85|
|net assets acquired|$ 110|
"""

    total_assets, total_liabilities = extract_values(table_text)
    leverage_ratio = compute_leverage_ratio(total_liabilities, total_assets)

    with open(args.output, 'w') as fout:
        fout.write(f"{leverage_ratio}")

if __name__ == '__main__':
    main()