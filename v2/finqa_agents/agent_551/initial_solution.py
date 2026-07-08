import argparse
import re

TABLE_MD = """
|company / index|2013|2014|2015|2016|2017|2018|
|-|-|-|-|-|-|-|
|teleflex incorporated|100|124|143|177|275|288|
|s&p 500 index|100|114|115|129|157|150|
|s&p 500 healthcare equipment & supply index|100|126|134|142|186|213|
"""

def parse_table(md: str):
    """Parse the markdown table and return a dict: {row_name: {year: value}}"""
    lines = [line.strip() for line in md.strip().splitlines() if line.strip()]
    # skip header and separator lines
    header = lines[0]
    years = [h.strip() for h in header.split('|')[2:-1]]  # skip first empty and label column, last empty due to trailing |
    data = {}
    for line in lines[2:]:  # skip header & delimiter
        cells = [c.strip() for c in line.split('|')][1:-1]  # remove leading and trailing empty cell
        company = cells[0].lower()
        values = cells[1:]
        year_values = {}
        for y, v in zip(years, values):
            # convert to int if possible
            try:
                year_values[int(y)] = float(v)
            except ValueError:
                year_values[int(y)] = float(re.sub(r'[^0-9.]', '', v))
        data[company] = year_values
    return data

def calculate_roi(start_value: float, end_value: float) -> str:
    roi = (end_value - start_value) / start_value * 100
    # format without decimal if integer
    if abs(roi - round(roi)) < 1e-6:
        roi_str = f"{int(round(roi))}%"
    else:
        roi_str = f"{roi:.2f}%"
    return roi_str

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    data = parse_table(TABLE_MD)
    teleflex = data['teleflex incorporated']
    roi_str = calculate_roi(teleflex[2013], teleflex[2014])

    with open(args.output, 'w') as f:
        f.write(roi_str)

if __name__ == '__main__':
    main()