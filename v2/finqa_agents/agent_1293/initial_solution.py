import argparse
import re
import sys

SCENARIO_WITH_TABLE = """
||weighted averageuseful life ( years )|
|-|-|
|purchased technology|6|
|customer contracts and relationships|10|
|trademarks|8|
|acquired rights to use technology|8|
|localization|1|
|other intangibles|3|
"""

def parse_table(scenario_text):
    """Parse the markdown-ish table embedded in the scenario text.

    Returns a dict mapping the intangible asset category to its weighted average useful life (years).
    """
    # We only want the lines that start with a single vertical bar (but not the header line that starts with '||')
    rows = {}
    for line in scenario_text.splitlines():
        line_strip = line.strip()
        # Match lines like |trademarks|8|
        if re.match(r"^\|[^|].*\|\d+\|$", line_strip):
            # Remove leading and trailing pipe and split by '|'
            parts = line_strip.strip('|').split('|')
            if len(parts) >= 2:
                category = parts[0].strip().lower()
                try:
                    value = float(parts[1].strip())
                except ValueError:
                    continue  # skip non-numeric entries
                rows[category] = value
    return rows

def compute_average(rows, categories):
    """Compute the average of the weighted average useful life for the specified categories."""
    values = []
    for cat in categories:
        key = cat.lower()
        if key not in rows:
            raise KeyError(f"Category '{cat}' not found in the table.")
        values.append(rows[key])
    return sum(values) / len(values)

def main():
    parser = argparse.ArgumentParser(description="Compute the average weighted average useful life for specific intangible asset categories.")
    parser.add_argument('--output', required=True, help='Path to the output file where the answer will be written.')
    args = parser.parse_args()

    rows = parse_table(SCENARIO_WITH_TABLE)
    target_categories = [
        'trademarks',
        'acquired rights to use technology'
    ]
    average_life = compute_average(rows, target_categories)

    # If the average is an integer, present it without decimal part, else as a float.
    if average_life.is_integer():
        answer = str(int(average_life))
    else:
        answer = str(average_life)

    # Write the answer to the specified output file
    with open(args.output, 'w') as f_out:
        f_out.write(answer)

if __name__ == '__main__':
    main()