import argparse
import re

def parse_table(table_str):
    """Parses the markdown style table included in the scenario and returns
    a mapping from obligation name to the value in the *payments due by period total* column.
    The function is generic enough so that we do not hard-code the numeric values –
    they are extracted from the table text itself.
    """
    rows = []
    for line in table_str.splitlines():
        line = line.strip()
        # data lines start and end with '|'
        if line.startswith('|') and line.endswith('|') and 'in millions' not in line.lower():
            rows.append(line)
    if not rows:
        raise ValueError("No data rows detected in the table text.")

    header = rows[0]  # already contains the column titles but we don't need them here
    data_rows = rows[1:]  # everything after header

    result = {}
    for r in data_rows:
        parts = [p.strip() for p in r.split('|')[1:-1]]  # drop the empty parts due to leading & trailing '|'
        if not parts:
            continue
        name = parts[0].lower()
        # the *total* column is always the first numeric value after the name
        total_raw = parts[1]
        # remove $ commas and spaces
        total_clean = re.sub(r'[^0-9\.]', '', total_raw)
        if total_clean:
            result[name] = float(total_clean)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # The table copied verbatim from the scenario (markdown style)
    table_text = """
|( in millions )|payments due by period total|payments due by period less than1 year|payments due by period 1 20133 years|payments due by period 3 20135 years|payments due by period more than5 years|
|-|-|-|-|-|-|
|operating lease obligations|$ 1245|$ 215|$ 348|$ 241|$ 441|
|capital purchase obligations1|12068|9689|2266|113|2014|
|other purchase obligations and commitments2|2692|1577|1040|55|20|
|tax obligations3|6120|490|979|979|3672|
|long-term debt obligations4|42278|1495|5377|8489|26917|
|other long-term liabilities5|1544|799|422|190|133|
|total6|$ 65947|$ 14265|$ 10432|$ 10067|$ 31183|
"""

    data = parse_table(table_text)

    long_term_debt = data.get('long-term debt obligations4')
    # The row name for the overall total might contain a trailing digit as in "total6"
    total_key = next((k for k in data.keys() if k.startswith('total')), None)
    if total_key is None:
        raise ValueError("Total obligations row not found while parsing the table.")
    overall_total = data[total_key]

    percentage = round(long_term_debt / overall_total * 100)
    answer = f"{percentage}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()