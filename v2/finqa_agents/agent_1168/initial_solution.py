import argparse, math, re


def parse_table(table_str):
    """Parse the markdown like table into list of dicts."""
    lines = [l.strip() for l in table_str.strip().split('\n') if l.strip()]
    # find header and separator lines
    header_line = None
    sep_index = None
    for idx, line in enumerate(lines):
        if line.startswith('|') and not header_line:
            header_line = line
        elif header_line and line.startswith('|-'):
            sep_index = idx
            break
    if header_line is None or sep_index is None:
        raise ValueError("Table header or separator not found")

    headers = [h.strip() for h in header_line.strip('|').split('|')]

    data = []
    for line in lines[sep_index+1:]:
        if not line.startswith('|'):
            # stop if we reach text outside the table
            break
        cols = [c.strip() for c in line.strip('|').split('|')]
        # if row shorter than headers, pad with empty strings
        while len(cols) < len(headers):
            cols.append('')
        row = {headers[i]: cols[i] for i in range(len(headers))}
        data.append(row)
    return data


def clean_number(text):
    """Convert a string like ' $ 91.15' or '4969' to float."""
    text = text.replace('$', '').replace(',', '').strip()
    # remove any leading/trailing non-number characters
    match = re.search(r"[-+]?[0-9]*\.?[0-9]+", text)
    if match:
        return float(match.group())
    else:
        return 0.0


TABLE_STR = """
|2016 period|total sharespurchased ( a )|averagepricepaid pershare|total sharespurchased aspartofpubliclyannouncedprograms ( b )|maximumnumber ofshares thatmay yet bepurchasedundertheprograms ( b )|
|-|-|-|-|-|
|october 1 2013 31|2277|$ 91.15|2245|61962|
|november 1 2013 30|1243|$ 103.50|1243|60719|
|december 1 2013 31|1449|$ 115.65|1449|59270|
|total|4969|$ 101.39|||"""


def compute_total_spent(table_rows):
    total_row = None
    for row in table_rows:
        if row['2016 period'].lower().startswith('total'):
            total_row = row
            break
    if not total_row:
        raise ValueError("Total row not found")

    shares_thousands = clean_number(total_row['total sharespurchased ( a )'])
    avg_price = clean_number(total_row['averagepricepaid pershare'])

    total_spent_thousands = shares_thousands * avg_price  # since shares already in thousands
    # Round to nearest integer as in the provided correct answer
    return int(round(total_spent_thousands))


def main(output_path):
    table_rows = parse_table(TABLE_STR)
    answer = compute_total_spent(table_rows)
    with open(output_path, 'w') as f:
        f.write(str(answer))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    main(args.output)