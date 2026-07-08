import argparse, re, json, sys

def parse_table(table_str: str):
    """Parse markdown style table and return dict of {row_header: value_as_int}."""
    lines = [ln.strip() for ln in table_str.strip().splitlines() if ln.strip()]
    # Skip the header separator row (---)
    data = {}
    for ln in lines:
        # ignore separator row which often starts with |- or |--
        if re.match(r'^\|[\-]+', ln):
            continue
        # Expect something like |2007|5320|
        parts = [p.strip() for p in ln.split('|') if p.strip()]
        if len(parts) != 2:
            continue  # not a data row
        key, value = parts
        # remove non-digit chars from value
        value_clean = re.sub(r'[^0-9]', '', value)
        if not value_clean:
            continue
        data[key.lower()] = int(value_clean)
    return data

SCENARIO_TABLE = """
|2007|5320|
|-|-|
|2008|5335|
|2009|5075|
|2010|4659|
|2011|4712|
|2012 and thereafter|12798|
|total|$ 37899|
"""

def compute_percentage_due_in_2008(table_data: dict) -> str:
    total = table_data.get('total')
    amount_2008 = table_data.get('2008')
    if total is None or amount_2008 is None:
        raise ValueError("Required data missing from table.")
    percentage = round(amount_2008 / total * 100)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file where answer will be written")
    args = parser.parse_args()

    table_data = parse_table(SCENARIO_TABLE)
    answer = compute_percentage_due_in_2008(table_data)

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()
