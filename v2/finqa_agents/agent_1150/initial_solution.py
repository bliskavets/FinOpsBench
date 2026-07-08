import argparse
import re
import sys

# The raw scenario text including the markdown looking table that was provided in the prompt.
SCENARIO = """
fis gaming business on june 1 , 2015 , we acquired certain assets of certegy check services , inc. , a wholly-owned subsidiary of fidelity national information services , inc .
( 201cfis 201d ) .
under the purchase arrangement , we acquired substantially all of the assets of its gaming business related to licensed gaming operators ( the 201cfis gaming business 201d ) , including relationships with gaming clients in approximately 260 locations as of the acquisition date , for $ 237.5 million , funded from borrowings on our revolving credit facility and cash on hand .
we acquired the fis gaming business to expand our direct distribution and service offerings in the gaming market .
the estimated acquisition-date fair values of major classes of assets acquired and liabilities assumed , including a reconciliation to the total purchase consideration , were as follows ( in thousands ) : .

----
Table:

|customer-related intangible assets|$ 143400|
|-|-|
|liabilities|-150 ( 150 )|
|total identifiable net assets|143250|
|goodwill|94250|
|total purchase consideration|$ 237500|
----

(goodwill arising from the acquisition and further narrative elided for brevity)
"""

def extract_numeric(cell: str) -> float:
    """Helper to clean a table cell and get it as float."""
    # remove currency symbols, parentheses, spaces, commas, and pipes
    cleaned = re.sub(r'[\$,\(\)\|]', '', cell)
    cleaned = cleaned.replace(',', '').strip()
    if cleaned == '':
        raise ValueError(f"Cannot extract number from empty string coming from cell: {cell}")
    return float(cleaned)

def get_table_lines(raw: str):
    """Return only the markdown table portion lines."""
    inside_table = False
    table_lines = []
    for line in raw.splitlines():
        if line.strip().startswith('Table'):
            inside_table = True
            continue  # skip the line that says 'Table:'
        if inside_table:
            if line.strip().startswith('----'):
                # reached the ending delimiter
                break
            # we care only lines containing pipe delimiters (|)
            if '|' in line:
                table_lines.append(line)
    return table_lines

def parse_table_to_dict(table_lines):
    """Parses the minimal markdown table into a dict of {first_column: second_column}"""
    d = {}
    for ln in table_lines:
        # line format example: |goodwill|94250|
        # We'll split on '|' but ignore empty at start / end
        parts = [p for p in ln.split('|') if p.strip() != '']
        if len(parts) < 2:
            continue  # separator row like |-|-|
        key = parts[0].strip().lower()
        value = parts[1].strip().lower()
        d[key] = value
    return d

def compute_goodwill_percentage():
    table_lines = get_table_lines(SCENARIO)
    table_dict = parse_table_to_dict(table_lines)

    goodwill_str = table_dict.get('goodwill')
    total_str = table_dict.get('total purchase consideration')
    if goodwill_str is None or total_str is None:
        raise KeyError("Required rows not found in the provided table text.")

    goodwill_amount = extract_numeric(goodwill_str)
    total_amount = extract_numeric(total_str)

    percentage = goodwill_amount / total_amount * 100
    # Round to one decimal as in expected answer (39.7%)
    return f"{percentage:.1f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='File to write the answer into')
    args = parser.parse_args()

    answer = compute_goodwill_percentage()

    # Write the answer to the output file
    with open(args.output, 'w') as f:
        f.write(answer)

def entrypoint():
    try:
        main()
    except Exception as e:
        # In a testing harness, we always want some output rather than crashing silently.
        print(f"Error during execution: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == '__main__':
    entrypoint()
