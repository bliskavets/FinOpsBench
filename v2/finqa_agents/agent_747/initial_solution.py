import argparse
import re

def parse_table(s):
    """Parses the markdown-like table and returns a dict mapping row name to list of values"""
    lines = [l.strip() for l in s.strip().splitlines() if l.strip()]
    # Remove header separator lines
    content_lines = []
    for l in lines:
        if re.match(r"^\|[-]+", l):
            continue
        content_lines.append(l)
    # First non-separator line after possible header is header with dates, skip it for rows
    header_found = False
    rows = {}
    for l in content_lines:
        if not header_found:
            header_found = True
            continue  # skip header
        parts = [p.strip() for p in l.split('|') if p.strip()]
        if not parts:
            continue
        row_name = parts[0].lower()
        # strip $ and spaces, convert to int
        values = []
        for v in parts[1:]:
            num_match = re.search(r"([\d.]+)", v.replace(',', ''))
            if num_match:
                values.append(float(num_match.group(1)))
        rows[row_name] = values
    return rows

SCENARIO_TABLE = """
| |12/31/2007|12/31/2008|12/31/2009|12/31/2010|12/31/2011|12/31/2012|
|-|-|-|-|-|-|-|
|lkq corporation|$ 100|$ 55|$ 93|$ 108|$ 143|$ 201|
|nasdaq stock market ( u.s. ) index|$ 100|$ 59|$ 86|$ 100|$ 98|$ 114|
|peer group|$ 100|$ 83|$ 100|$ 139|$ 187|$ 210|
"""

def compute_cumulative_return_percentage(values, start_index, end_index):
    start_val = values[start_index]
    end_val = values[end_index]
    return (end_val - start_val) / start_val * 100

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    rows = parse_table(SCENARIO_TABLE)
    lkq_values = rows['lkq corporation']
    # Index 0 corresponds to 12/31/2007, last index 5 corresponds to 12/31/2012
    percent = compute_cumulative_return_percentage(lkq_values, 0, 5)
    # Round to nearest integer as per financial reporting style
    answer = f"{int(round(percent))}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()