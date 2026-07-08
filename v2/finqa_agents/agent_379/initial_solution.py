import argparse
import re


def extract_table_data(scenario: str):
    """Extracts label and numeric value from the markdown table in the scenario.
    Returns a list of (label, value) pairs where value is a float.
    """
    lines = scenario.strip().splitlines()
    in_table = False
    data = []
    for line in lines:
        line = line.strip()
        # Detect start of table (a separator with pipes and dashes)
        if line.startswith("----"):
            in_table = not in_table  # toggles at each '----' line
            continue
        if not in_table:
            continue
        # We are inside table content (between the two '----' lines)
        # Skip header separator row (| -|-|)
        if re.match(r"\|[-\s]*\|", line):
            continue
        if line.startswith("|") and line.count("|") >= 2:
            parts = [p.strip() for p in line.strip('|').split('|')]
            if len(parts) >= 2:
                label = parts[0]
                # Remove any characters like $ , ( ) and spaces
                num_str = parts[1]
                # Extract the first number (may have parentheses indicating negative)
                # Remove $ and commas
                num_clean = num_str.replace('$', '').replace(',', '').strip()
                # Detect negative numbers presented in parentheses
                negative = False
                if num_clean.startswith('(') and num_clean.endswith(')'):
                    negative = True
                    num_clean = num_clean[1:-1]
                try:
                    value = float(num_clean)
                    if negative:
                        value = -value
                    data.append((label, value))
                except ValueError:
                    # Skip if not a valid number
                    pass
    return data


def calculate_percentage(table_data):
    """Calculate percentage of 'property and equipment and other assets' among total assets."""
    target_label = 'property and equipment and other assets'
    # Assets are the rows with positive values (liabilities are negative)
    total_assets = sum(value for label, value in table_data if value > 0)
    target_value = None
    for label, value in table_data:
        if label.strip().lower() == target_label:
            target_value = value
            break
    if target_value is None or total_assets == 0:
        raise ValueError("Required data not found in the table.")
    percentage = (target_value / total_assets) * 100
    return round(percentage, 2)


def main():
    parser = argparse.ArgumentParser(description="Compute percentage of property and equipment among total assets.")
    parser.add_argument('--output', required=True, help='Path to the output file')
    args = parser.parse_args()

    # Full scenario with table (excerpt needed for parsing)
    scenario = """
    humana inc .
    notes to consolidated financial statements 2014 ( continued ) in any spe transactions .
    ...
    ----
    Table:

    ||( in thousands )|
    |-|-|
    |cash and cash equivalents|$ 15270|
    |investment securities|84527|
    |premiums receivable and other current assets|20616|
    |property and equipment and other assets|6847|
    |medical and other expenses payable|-71063 ( 71063 )|
    |other current liabilities|-21604 ( 21604 )|
    |other liabilities|-82 ( 82 )|
    |net tangible assets acquired|$ 34511|
    ----
    .
    """

    table_data = extract_table_data(scenario)
    percentage = calculate_percentage(table_data)
    answer = f"{percentage:.2f}%"

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()