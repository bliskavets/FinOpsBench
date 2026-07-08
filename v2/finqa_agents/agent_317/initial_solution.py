import argparse
import re

SCENARIO_TABLE = """
||software|other intangible assets|
|-|-|-|
|engineered products and solutions|5|33|
|global rolled products|5|9|
|transportation and construction solutions|5|16|
"""

def parse_markdown_table(md: str):
    """Very small markdown table parser that returns list of rows (list of str)."""
    rows = []
    for line in md.strip().splitlines():
        line = line.strip()
        # Skip separator line that starts with |-
        if not line.startswith('|'):
            continue
        if line.startswith('|-'):
            continue
        # split by '|' and strip
        cells = [c.strip() for c in line.split('|')[1:-1]]  # skip first and last empty from leading and trailing |
        rows.append(cells)
    return rows


def compute_difference():
    rows = parse_markdown_table(SCENARIO_TABLE)
    # First row after header is header row itself: ['', 'software', 'other intangible assets'] or similar
    header = rows[0]
    # Expect header contains 'software' and 'other intangible assets'
    software_idx = header.index('software')
    other_idx = header.index('other intangible assets')
    # iterate rows to find required segment
    target_segment = 'transportation and construction solutions'
    for r in rows[1:]:  # skip header row
        segment = r[0].lower()
        if segment == target_segment:
            software_years = int(re.findall(r"\d+", r[software_idx])[0])
            other_years = int(re.findall(r"\d+", r[other_idx])[0])
            return str(other_years - software_years)
    raise ValueError("Segment not found")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    answer = compute_difference()

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()