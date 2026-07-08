import argparse
import re
import json

SCENARIO_TEXT = """
certain mortgage loans citigroup has elected the fair value option for certain purchased and originated prime fixed-rate and conforming adjustable-rate first mortgage loans held-for-sale .
these loans are intended for sale or securitization and are hedged with derivative instruments .
the company has elected the fair value option to mitigate accounting mismatches in cases where hedge .

----
Table:

|in millions of dollars|december 31 2009|december 31 2008|
|-|-|-|
|carrying amount reported on the consolidated balance sheet|$ 3338|$ 4273|
|aggregate fair value in excess of unpaid principalbalance|55|138|
|balance of non-accrual loans or loans more than 90 days past due|4|9|
|aggregate unpaid principal balance in excess of fair value for non-accrualloans or loans more than 90 days past due|3|2|
----

(the rest of the scenario text is not necessary for this computation)"""

def extract_numbers_from_table(text: str):
    """Parse the markdown table inside the scenario text and return a dict
    mapping row header -> (value_2009, value_2008) as integers.
    """
    # Locate the table between the first pair of ---- markers after the word Table:
    table_match = re.search(r"Table:\s*(.*?)----", text, flags=re.S)
    if not table_match:
        return {}
    table_block = table_match.group(1)

    rows = [line.strip() for line in table_block.splitlines() if line.strip()]
    # Skip header (first two lines)
    data_rows = [r for r in rows if not r.startswith('|-') and not r.startswith('|in millions')]

    result = {}
    for row in data_rows:
        # Expect pattern: |description|val2009|val2008|
        parts = [p.strip() for p in row.strip('|').split('|')]
        if len(parts) < 3:
            continue
        desc, v2009, v2008 = parts[0], parts[1], parts[2]
        # Clean numbers: remove $, commas, spaces
        def clean(val):
            val = val.replace('$', '').replace(',', '').strip()
            # There might be spaces between digits
            val = val.replace(' ', '')
            if val == '' or val == '-':
                return None
            try:
                return int(val)
            except ValueError:
                return None
        num2009 = clean(v2009)
        num2008 = clean(v2008)
        result[desc.lower()] = (num2009, num2008)
    return result

def compute_change(data: dict, row_key: str) -> int:
    """Return 2009-2008 for the specified row_key (case-insensitive)"""
    for key in data:
        if key == row_key.lower():
            v2009, v2008 = data[key]
            if v2009 is None or v2008 is None:
                raise ValueError("Missing numeric values for row")
            return v2009 - v2008
    raise KeyError(f"Row '{row_key}' not found in table")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    table_data = extract_numbers_from_table(SCENARIO_TEXT)
    change_value = compute_change(table_data, 'carrying amount reported on the consolidated balance sheet')

    # Write the answer as a string
    with open(args.output, 'w') as f:
        f.write(str(change_value))

if __name__ == '__main__':
    main()