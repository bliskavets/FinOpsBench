import argparse
import re

SCENARIO = """
notes to consolidated financial statements 2014 ( continued ) owns the remaining 44% ( 44 % ) .
we purchased our share of gpap philippines for $ 10.9 million .
... (scenario text continues) ...

----
Table:

|goodwill|$ 6286|
|-|-|
|customer-related intangible assets|3248|
|contract-based intangible assets|952|
|trademark|224|
|property and equipment|300|
|total assets acquired|11010|
|minority interest in equity of subsidiary ( at historical cost )|-132 ( 132 )|
|net assets acquired|$ 10878|
----

all of the goodwill associated with the acquisition is non-deductible for tax purposes .
"""

# Pattern to capture table rows of the form |name|value|
ROW_PATTERN = re.compile(r"\|([^|]+?)\|([^|]+?)\|")


def extract_table_rows(text):
    """Return list of (key, value_str)."""
    rows = ROW_PATTERN.findall(text)
    cleaned = []
    for key, value in rows:
        key = key.strip().lower()
        value = value.strip().lower()
        cleaned.append((key, value))
    return cleaned


def parse_number(value_str):
    """Convert strings like '$ 6,286', '11010', '300' to float (no thousands)."""
    # remove dollar sign, commas, parentheses
    value_str = value_str.replace('$', '').replace(',', '').strip()
    # If there is a space between sign and number, keep last token numeric
    # Sometimes value includes parenthesis comment, e.g. '-132 ( 132 )'
    if '(' in value_str:
        value_str = value_str.split('(')[0].strip()
    # Handle negative numbers
    try:
        return float(value_str)
    except ValueError:
        # Attempt second token
        tokens = value_str.split()
        for tok in tokens:
            try:
                return float(tok)
            except ValueError:
                continue
        raise


def compute_tangible_percentage(rows):
    property_val = None
    total_val = None
    for key, valstr in rows:
        if 'property and equipment' in key:
            property_val = parse_number(valstr)
        if 'total assets acquired' in key:
            total_val = parse_number(valstr)
    if property_val is None or total_val is None:
        raise ValueError('Required data missing')
    percent = (property_val / total_val) * 100
    # Round to one decimal place as in expected answer
    return round(percent, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    rows = extract_table_rows(SCENARIO)
    percent = compute_tangible_percentage(rows)
    answer = f"{percent}%"

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()
