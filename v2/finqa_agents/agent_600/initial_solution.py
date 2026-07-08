import argparse
import re
import sys

SCENARIO_TEXT = """
synopsys , inc .
notes to consolidated financial statements 2014continued the aggregate purchase price consideration was approximately us$ 417.0 million .
as of october 31 , 2012 , the total purchase consideration and the preliminary purchase price allocation were as follows: .

----
Table:

||( in thousands )|
|-|-|
|cash paid|$ 373519|
|fair value of shares to be acquired through a follow-on merger|34054|
|fair value of equity awards allocated to purchase consideration|9383|
|total purchase consideration|$ 416956|
|goodwill|247482|
|identifiable intangibles assets acquired|108867|
|cash and other assets acquired|137222|
|liabilities assumed|-76615 ( 76615 )|
|total purchase allocation|$ 416956|
----

(remaining narrative omitted for brevity)
"""


def extract_table(text: str):
    """Extract rows that look like |key|value| and return a dict key->value_str"""
    rows = {}
    in_table = False
    for line in text.splitlines():
        line = line.strip()
        if line.startswith('----') and not in_table:
            # first delimiter, table starting soon
            in_table = True
            continue
        if in_table:
            if line.startswith('----'):
                # table ends
                break
            # consider only rows that start with '|'
            if line.startswith('|') and line.count('|') >= 2:
                parts = [part.strip() for part in line.split('|')[1:-1]]  # drop first and last empty due to leading and trailing |
                if len(parts) == 2:
                    key, value = parts
                    rows[key.lower()] = value
    return rows


def normalize_number(value: str) -> int:
    """Convert a string like '$ 416,956' or '-76615 ( 76615 )' to an int"""
    # Remove anything in parentheses and following because that's explanatory.
    value = value.split('(')[0]
    # Remove $ commas and spaces
    value = value.replace('$', '').replace(',', '').replace(' ', '')
    # Remove trailing or leading whitespace (already none)
    if value == '':
        return 0
    # Handle negatives starting with '-'
    try:
        return int(value)
    except ValueError:
        # If still error, fallback to regex digits with optional sign
        match = re.search(r'-?\d+', value)
        if match:
            return int(match.group())
        raise


def compute_percentage():
    rows = extract_table(SCENARIO_TEXT)

    goodwill = normalize_number(rows.get('goodwill', '0'))
    intangibles = normalize_number(rows.get('identifiable intangibles assets acquired', '0'))
    total_purchase = normalize_number(rows.get('total purchase consideration', '0'))

    if total_purchase == 0:
        raise ValueError("Total purchase consideration not found or zero")

    ratio = (goodwill + intangibles) / total_purchase * 100
    percent_int = round(ratio)
    return f"{percent_int}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file to write the answer')
    args = parser.parse_args()

    answer = compute_percentage()

    # write to output
    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()