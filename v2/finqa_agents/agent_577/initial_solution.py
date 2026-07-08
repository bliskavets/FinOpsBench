import argparse

SCENARIO_DESCRIPTION = """
future minimum lease commitments for office premises and equipment under non-cancelable leases , along with minimum sublease rental income to be received under non-cancelable subleases , are as follows : period rent obligations sublease rental income net rent .

|period|rent obligations|sublease rental income|net rent|
|-|-|-|-|
|2008|$ 323.9|$ -40.9 ( 40.9 )|$ 283.0|
|2009|300.9|-37.5 ( 37.5 )|263.4|
|2010|267.7|-31.0 ( 31.0 )|236.7|
|2011|233.7|-25.7 ( 25.7 )|208.0|
|2012|197.9|-20.2 ( 20.2 )|177.7|
|2013 and thereafter|871.0|-33.1 ( 33.1 )|837.9|
|total|$ 2195.1|$ -188.4 ( 188.4 )|$ 2006.7|
"""

# Years we are interested in
TARGET_YEARS = {"2008", "2009", "2010", "2011", "2012"}

def extract_rent_obligations(table_markdown: str):
    """Parse the markdown table and return a dict {period: rent_obligations (float)}."""
    lines = [line.strip() for line in table_markdown.splitlines() if line.strip()]
    # Find the line index where table starts (first line containing '|period')
    start_idx = None
    for idx, line in enumerate(lines):
        if line.lower().startswith('|period'):
            start_idx = idx
            break
    if start_idx is None:
        raise ValueError("Could not locate table header in scenario description")
    # The header row, separator row, then data rows until a blank or end
    # We'll iterate from start_idx+2 until line not starting with '|'
    data_rows = []
    for line in lines[start_idx + 2:]:
        if not line.startswith('|'):
            break
        data_rows.append(line)

    rent_dict = {}
    for row in data_rows:
        # Each cell is between | ... |
        cells = [cell.strip() for cell in row.strip('|').split('|')]
        if len(cells) < 2:
            continue
        period_label = cells[0]
        rent_str = cells[1]
        # Remove $ and commas and any trailing/leading spaces
        rent_clean = rent_str.replace('$', '').replace(',', '').strip()
        try:
            rent_value = float(rent_clean)
        except ValueError:
            # Sometimes the period row like "2013 and thereafter" may not be purely numeric but rent is numeric
            try:
                rent_value = float(rent_clean.split()[0])
            except Exception:
                continue
        rent_dict[period_label] = rent_value
    return rent_dict

def compute_range(rent_dict, years):
    values = [v for k, v in rent_dict.items() if k in years]
    if not values:
        raise ValueError("No rent obligation values found for the specified years")
    range_value = max(values) - min(values)
    # The sample answer shows without decimal if .0
    if range_value.is_integer():
        return str(int(range_value))
    else:
        # Keep one decimal as in source data
        return f"{range_value:.1f}"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    rent_dict = extract_rent_obligations(SCENARIO_DESCRIPTION)
    answer = compute_range(rent_dict, TARGET_YEARS)

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()