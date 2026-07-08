import argparse
import re

def parse_table(table_str):
    """Parse the markdown-like table in the scenario and return a dict of rows
    keyed by the row label with a list of numeric values (floats)."""
    lines = [ln.strip() for ln in table_str.strip().splitlines() if ln.strip()]
    # Identify the header separator (---) to locate the header row and the data rows
    # We expect something like:
    # ||september 30 2006|september 30 2007|...
    header_line = None
    data_start_idx = None
    for idx, ln in enumerate(lines):
        if ln.startswith("||"):
            header_line = ln
            data_start_idx = idx + 2  # skip the header and the separator (|-|-|-|..)
            break
    if header_line is None:
        raise ValueError("Header line not found in table string")

    # Extract the individual column headers
    # Remove the leading '||', split by '|', drop empty strings
    headers = [h.strip() for h in header_line[2:].split('|') if h.strip()]

    # Process data rows starting from data_start_idx until end of list
    table = {}
    for ln in lines[data_start_idx:]:
        if ln.startswith('----'):
            break  # reached the line that indicates the end of the table block
        if not ln.startswith('|'):
            continue
        # Remove leading and trailing '|', then split
        parts = [p.strip() for p in ln.strip('|').split('|')]
        if not parts:
            continue
        row_label = parts[0].lower()
        values = []
        for cell in parts[1:]:
            # Extract number using regex (handles $ and commas)
            num_match = re.search(r"[-+]?[0-9]*\.?[0-9]+", cell.replace(',', ''))
            if num_match:
                values.append(float(num_match.group()))
            else:
                values.append(None)
        table[row_label] = values
    return headers, table


def compute_cumulative_return(start_value, end_value):
    return round((end_value - start_value) / start_value * 100)


def main(output_path):
    scenario_table = """
    ||september 30 2006|september 30 2007|september 30 2008|september 30 2009|september 30 2010|september 30 2011|
    |-|-|-|-|-|-|-|
    |apple inc .|$ 100|$ 199|$ 148|$ 241|$ 369|$ 495|
    |s&p 500|$ 100|$ 116|$ 91|$ 85|$ 93|$ 94|
    |s&p computer hardware|$ 100|$ 148|$ 124|$ 147|$ 174|$ 197|
    |dow jones us technology|$ 100|$ 123|$ 94|$ 104|$ 117|$ 120|
    ----
    """
    headers, table = parse_table(scenario_table)
    apple_key = 'apple inc .'
    if apple_key not in table:
        raise KeyError(f"Could not find '{apple_key}' row in table")
    apple_values = table[apple_key]
    if len(apple_values) < 6:
        raise ValueError("Unexpected number of columns for Apple Inc. row")
    start_value = apple_values[0]
    end_value = apple_values[-1]
    cumulative_return_pct = compute_cumulative_return(start_value, end_value)
    answer = f"{cumulative_return_pct}%"
    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    main(args.output)
