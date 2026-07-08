import argparse
import re

# Scenario description and table data (embedded as multi-line string)
# In a real environment this could be loaded from a file or other source
SCENARIO_TABLE = """
|tier 1 common under basel i rules|$ 140342|
|-|-|
|adjustments related to aoci for afs securities and defined benefit pension and opeb plans|4077|
|all other adjustments|-453 ( 453 )|
|estimated tier 1 common under basel iii rules|$ 143966|
|estimated risk-weighted assets under basel iii rules ( a )|$ 1647903|
|estimated tier 1 common ratio under basel iii rules ( b )|8.7% ( 8.7 % )|
"""

def _extract_numeric(cell: str) -> float:
    """Extract a numeric value from a table cell (removes $, commas, parentheses, etc.)."""
    # remove dollar signs, commas, percentage signs, and parentheses
    cleaned = re.sub(r"[\$,()%]", "", cell)
    # remove multiple spaces and trim
    cleaned = re.sub(r"\s+", "", cleaned)
    try:
        return float(cleaned)
    except ValueError:
        # If the cleaned string is empty or not a number, return NaN
        return float('nan')


def parse_table(table_str: str):
    """Parse the markdown-like table into a simple dict of header -> value."""
    rows = []
    for line in table_str.strip().splitlines():
        line = line.strip()
        if not line.startswith("|") or line.count('|') < 2:
            continue  # skip non-row lines
        # Split on '|' ignoring the first empty element and last empty element if exists
        parts = [p.strip() for p in line.split('|')[1:-1]]
        if len(parts) == 2:
            rows.append(parts)
    return {key.lower(): value for key, value in rows}


def calculate_percentage():
    table_dict = parse_table(SCENARIO_TABLE)

    tier1_common_raw = table_dict.get('tier 1 common under basel i rules', '')
    adjustments_raw = table_dict.get('adjustments related to aoci for afs securities and defined benefit pension and opeb plans', '')

    tier1_common = _extract_numeric(tier1_common_raw)
    adjustments = _extract_numeric(adjustments_raw)

    if tier1_common == 0 or tier1_common != tier1_common:
        raise ValueError("Failed to parse tier 1 common value from table.")

    percentage = adjustments / tier1_common * 100
    # Round to one decimal place to match the expected format (2.9%)
    return f"{round(percentage, 1)}%"


def main():
    parser = argparse.ArgumentParser(description="Calculate percentage of adjustments related to AOCI as part of Tier 1 Common.")
    parser.add_argument('--output', required=True, help='Path to output file where the answer will be stored.')
    args = parser.parse_args()

    answer = calculate_percentage()

    # Write the answer to the specified output file
    with open(args.output, 'w') as f:
        f.write(answer)

    # Also print to stdout for convenience (optional)
    print(answer)


if __name__ == '__main__':
    main()
