import sys
import re

# Scenario text containing the table. In real life this would be read from a file or an API.
SCENARIO_TEXT = """
item 7 .
management 2019s discussion and analysis of financial condition and results of operations the following discussion and analysis is based primarily on the consolidated financial statements of welltower inc .
...
----
Table:

|type of property|noi ( 1 )|percentage of noi|number of properties|
|-|-|-|-|
|triple-net|$ 967084|43.3% ( 43.3 % )|573|
|seniors housing operating|880026|39.5% ( 39.5 % )|443|
|outpatient medical|384068|17.2% ( 17.2 % )|270|
|totals|$ 2231178|100.0% ( 100.0 % )|1286|
----
"""

def extract_number(value: str) -> int:
    """Helper to turn a cell value that should be an int into int."""
    # keep only digits and commas, then remove commas
    digits = re.sub(r"[^0-9]", "", value)
    return int(digits) if digits else 0


def parse_table(text: str):
    """Parses markdown table from the scenario text and returns list of dict rows."""
    lines = [l.strip() for l in text.splitlines() if l.strip().startswith('|')]
    # remove any separator lines (---)
    header_line = lines[0]
    headers = [h.strip() for h in header_line.strip('|').split('|')]

    rows = []
    for line in lines[2:]:  # skip header and separator
        if set(line.strip()) == {'|', '-'}:
            continue  # skip separator if any slipped through
        parts = [p.strip() for p in line.strip('|').split('|')]
        if len(parts) != len(headers):
            continue  # malformed
        row = dict(zip(headers, parts))
        rows.append(row)
    return rows


def compute_total_properties(rows):
    total = 0
    for row in rows:
        prop_type = row['type of property'].lower()
        if prop_type in {"triple-net", "seniors housing operating"}:
            total += extract_number(row['number of properties'])
    return total


def main():
    # parse command line for --output <file>
    output_path = None
    for i, arg in enumerate(sys.argv):
        if arg == '--output' and i + 1 < len(sys.argv):
            output_path = sys.argv[i + 1]
            break
    if output_path is None:
        print("Usage: python initial_solution.py --output <file>")
        sys.exit(1)

    rows = parse_table(SCENARIO_TEXT)
    answer = compute_total_properties(rows)

    # write answer as string
    with open(output_path, 'w') as f:
        f.write(str(answer))

if __name__ == '__main__':
    main()