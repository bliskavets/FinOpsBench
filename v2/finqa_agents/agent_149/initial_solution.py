import argparse
import re
import json

SCENARIO_TABLE = """
||12/31/2010|12/31/2011|12/31/2012|12/31/2013|12/31/2014|12/31/2015|
|-|-|-|-|-|-|-|
|hum|$ 100|$ 162|$ 128|$ 195|$ 274|$ 343|
|s&p 500|$ 100|$ 102|$ 118|$ 157|$ 178|$ 181|
|peer group|$ 100|$ 110|$ 129|$ 177|$ 226|$ 239|
"""

# Columns headers are dates, rows are investment vehicles.
# The task: find highest return for the first year (i.e., change from 12/31/2010 to 12/31/2011).

def parse_table(table_str):
    """Parse the markdown-like table and return a dict structure:
    {
        'hum': {'12/31/2010': 100.0, '12/31/2011': 162.0, ...},
        ...
    }
    """
    lines = [ln.strip() for ln in table_str.strip().splitlines() if ln.strip()]
    # First line contains the header row starting with empty cell '||'
    header_line = lines[0]
    # split by '|', ignore empty strings
    headers = [cell.strip() for cell in header_line.split('|') if cell.strip()]
    # headers now like ['12/31/2010', ...]
    data = {}
    for ln in lines[3:]:  # skip header, separator, alignment row
        cells = [c.strip() for c in ln.split('|') if c.strip()]
        if not cells:
            continue
        key = cells[0].lower()  # standardize key
        values = {}
        for h, v in zip(headers, cells[1:]):
            # remove $ and commas
            num_str = re.sub(r'[^0-9.-]', '', v)
            if num_str:
                values[h] = float(num_str)
        data[key] = values
    return data

def compute_first_year_returns(data):
    """Compute percentage returns from 2010 to 2011 for each key."""
    returns = {}
    for key, vals in data.items():
        start = vals.get('12/31/2010')
        end = vals.get('12/31/2011')
        if start is None or end is None:
            continue
        pct = (end - start) / start * 100
        returns[key] = pct
    return returns

def main(output_path):
    table_data = parse_table(SCENARIO_TABLE)
    first_year_returns = compute_first_year_returns(table_data)
    # Find highest
    highest_pct = max(first_year_returns.values())
    # Format as integer percentage with % sign, matching example (62%)
    if highest_pct.is_integer():
        answer = f"{int(highest_pct)}%"
    else:
        # keep one decimal if needed
        answer = f"{highest_pct:.1f}%"
    with open(output_path, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute highest return for first year of investment.")
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    main(args.output)