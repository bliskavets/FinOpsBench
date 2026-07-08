import argparse
import re

TABLE_TEXT = """
|new sites ( acquired or constructed )|2010|2009|2008|
|-|-|-|-|
|domestic|947|528|160|
|international ( 1 )|6865|3022|801|
"""

def parse_table(table_text: str):
    """Parse the markdown table and return a dict with 2010 counts for each category."""
    rows = [line.strip() for line in table_text.strip().splitlines() if line.strip()]
    data = {}
    for row in rows:
        if row.startswith('|') and not set(row) <= {'|', '-', ' '}:
            # data row
            # remove leading and trailing pipe, then split
            parts = row.strip('|').split('|')
            # Normalize key by stripping extra spaces and lowering
            key = re.sub(r"\s+", " ", parts[0]).strip().lower()
            try:
                value_2010 = int(parts[1])
            except ValueError:
                continue
            data[key] = value_2010
    return data

def compute_percentage(data: dict):
    domestic = data.get('domestic', 0)
    international_key = next((k for k in data if k.startswith('international')), None)
    international = data.get(international_key, 0) if international_key else 0
    total = domestic + international
    if total == 0:
        return None
    percent_intl = international / total * 100
    # round to one decimal place like 87.9
    return round(percent_intl, 1)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    data_2010 = parse_table(TABLE_TEXT)
    percent_intl = compute_percentage(data_2010)
    answer = f"{percent_intl}%" if percent_intl is not None else "Unable to compute"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()