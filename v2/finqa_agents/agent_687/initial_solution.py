import argparse
import re

def extract_values(table_str):
    """Extract natural gas marketed values for 2010 and 2011 from the markdown table string.
    Returns tuple (value_2010, value_2011)
    """
    # Find the row that starts with natural gas marketed
    pattern_row = re.compile(r"\|\s*natural gas marketed\s*\( bcf \)\s*\|([^\n]+)\n", re.IGNORECASE)
    match = pattern_row.search(table_str)
    if not match:
        raise ValueError("Could not locate the 'natural gas marketed' row in the table.")

    # Split the captured group by '|' to get the three yearly numbers
    row_data = match.group(1).strip().split('|')
    # Clean and convert to int
    cleaned = []
    for item in row_data:
        item = item.strip()
        if item.startswith('$'):
            # not expected but leave placeholder
            item = item.replace('$', '')
        # Remove commas if any
        item = item.replace(',', '')
        # Capture only digits and possibly minus sign/decimal
        num_match = re.search(r"-?\d+", item)
        if num_match:
            cleaned.append(int(num_match.group()))
    if len(cleaned) < 3:
        raise ValueError("Unexpected format for natural gas marketed row.")
    value_2012, value_2011, value_2010 = cleaned[:3]
    return value_2010, value_2011


def compute_percentage_difference(val_2010, val_2011):
    diff = (val_2011 - val_2010) / val_2010 * 100
    # Round to nearest integer, preserving sign
    diff_rounded = int(round(diff))
    return f"{diff_rounded}%"


def main():
    parser = argparse.ArgumentParser(description="Initial solution for percentage difference in natural gas marketed between 2010 and 2011.")
    parser.add_argument('--output', required=True, help='Path to the output file where the answer will be written')
    args = parser.parse_args()

    # Raw scenario table string (copied exactly as provided in scenario description)
    table_str = """
    |operating information|years ended december 31 , 2012|years ended december 31 , 2011|years ended december 31 , 2010|
    |-|-|-|-|
    |natural gas marketed ( bcf )|709|845|919|
    |natural gas gross margin ( $ /mcf )|$ -0.07 ( 0.07 )|$ 0.06|$ 0.18|
    |physically settled volumes ( bcf )|1433|1724|1874|
    """

    val_2010, val_2011 = extract_values(table_str)
    answer = compute_percentage_difference(val_2010, val_2011)

    # Write answer to file
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()