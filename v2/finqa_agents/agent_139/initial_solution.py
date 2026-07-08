import argparse
import re

SCENARIO_TABLE = """
|revenue|$ 9362.2|$ 9244.9|
|income from continuing operations available to common stockholders|285.7|423.2|
|basic earnings per share|.76|1.10|
|diluted earnings per share|.75|1.09|
"""

def extract_number(row_name: str) -> float:
    """Extract the numeric value corresponding to `row_name` for the 2008 column
    (first numeric column) from the SCENARIO_TABLE string.
    Returns the value as float.
    """
    pattern = rf"\|{re.escape(row_name)}\|([^|]+)\|"  # grab first value after row name
    match = re.search(pattern, SCENARIO_TABLE, re.IGNORECASE)
    if not match:
        raise ValueError(f"Row '{row_name}' not found in table.")
    # clean the extracted string: remove $, commas, spaces
    raw = match.group(1).strip()
    raw = raw.replace('$', '').replace(',', '').strip()
    # some values like '.76' start with a dot – prepend a zero for float conversion safety
    if raw.startswith('.'):
        raw = '0' + raw
    return float(raw)

def compute_shares_available() -> float:
    """Compute number of shares available for basic EPS in millions (income / EPS)."""
    income = extract_number('income from continuing operations available to common stockholders')
    basic_eps = extract_number('basic earnings per share')
    shares = income / basic_eps  # result already in millions of shares
    # round to one decimal place as presented in the financial statements
    return round(shares, 1)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    shares_available = compute_shares_available()

    with open(args.output, 'w') as f:
        f.write(f"{shares_available}")

if __name__ == "__main__":
    main()