import argparse
import re

# The scenario description and the table (the agent will *not* see the table later, but
# for the purpose of creating the ground-truth answer we are allowed to embed it here)
SCENARIO_AND_TABLE = """
|strategic merchandise units|fiscal years ended january 31 , 2018|fiscal years ended january 31 , 2017|fiscal years ended january 31 , 2016|
|-|-|-|-|
|grocery|56% ( 56 % )|56% ( 56 % )|56% ( 56 % )|
|health and wellness|11% ( 11 % )|11% ( 11 % )|11% ( 11 % )|
|general merchandise|33% ( 33 % )|33% ( 33 % )|33% ( 33 % )|
|total|100% ( 100 % )|100% ( 100 % )|100% ( 100 % )|
"""


def extract_percentage(row_line: str) -> float:
    """Extract the first percentage number that appears in the row line and return it as float."""
    # Search for something that looks like `56%` or `56 %` – the first group of digits before `%`
    match = re.search(r"(\d+(?:\.\d+)?)\s*%", row_line)
    if not match:
        raise ValueError(f"No percentage found in row: {row_line}")
    return float(match.group(1))


def get_percentages(table_text: str):
    """Parse the markdown table and return the 2018 percentages for each strategic unit"""
    # Split into lines and disregard the header separator ( --- ) line
    lines = [ln.strip() for ln in table_text.strip().splitlines() if ln.strip()]

    # We expect lines in order: header, separator, then rows
    data_rows = lines[2:]  # Skip header and separator

    percentages_2018 = {}
    for row in data_rows:
        # Each row is pipe-delimited markdown: |grocery|56% ( 56 % )|56% ( 56 % )|56% ( 56 % )|
        columns = [col.strip() for col in row.strip('|').split('|')]
        if len(columns) < 2:
            continue
        unit_name = columns[0].lower()
        percent_2018_raw = columns[1]
        percentages_2018[unit_name] = extract_percentage(percent_2018_raw)
    return percentages_2018


def compute_ratio_grocery_to_health(table_text: str) -> float:
    percents = get_percentages(table_text)
    grocery = percents.get('grocery')
    health = percents.get('health and wellness')
    if grocery is None or health is None:
        raise ValueError("Required strategic units not found in table.")
    return grocery / health


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to the file where the answer will be written')
    args = parser.parse_args()

    ratio = compute_ratio_grocery_to_health(SCENARIO_AND_TABLE)

    # Round to one decimal as in the provided correct answer (5.1)
    answer = f"{round(ratio, 1)}"

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    main()
