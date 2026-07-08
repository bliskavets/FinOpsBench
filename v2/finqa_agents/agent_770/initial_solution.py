import argparse, re, json, math

def extract_number(cell: str) -> float:
    """Extract numeric value from a table cell like '$ 2272' or '2272'. Returns float."""
    # Remove dollar signs, commas, parentheses for negatives, spaces
    cell = cell.strip()
    negative = False
    # Handle parentheses indicating negative
    if cell.startswith('(') and cell.endswith(')'):
        negative = True
        cell = cell[1:-1]
    # Remove dollar sign and spaces
    cell = cell.replace('$', '').replace(',', '').replace(' ', '')
    # Sometimes there is still trailing or leading characters like 'nm'. Keep only digits and dot
    match = re.search(r"[-]?\d*\.?\d+", cell)
    if not match:
        raise ValueError(f"Could not parse numeric value from '{cell}'")
    value = float(match.group())
    if negative:
        value = -value
    return value

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Raw table string copied from the scenario. Only the relevant part is included for simplicity.
    TABLE_RAW = """|in millions of dollars|2018|2017|2016|% (  % ) change2018 vs . 2017|% (  % ) change2017 vs . 2016|
|-|-|-|-|-|-|
|net interest revenue|$ 2254|$ 2000|$ 3045|13% ( 13 % )|( 34 ) % (  % )|
|non-interest revenue|-171 ( 171 )|1132|2188|nm|-48 ( 48 )|
|total revenues net of interest expense|$ 2083|$ 3132|$ 5233|( 33 ) % (  % )|( 40 ) % (  % )|
|total operating expenses|$ 2272|$ 3814|$ 5042|( 40 ) % (  % )|( 24 ) % (  % )|
|net credit losses|$ 21|$ 149|$ 435|( 86 ) % (  % )|( 66 ) % (  % )|"""

    # Split into rows excluding header separators
    rows = [line for line in TABLE_RAW.split('\n') if line.startswith('|') and not line.startswith('|-')]
    header = rows[0].split('|')[1:-1]  # not used
    data_rows = rows[1:]

    value_2018 = value_2016 = None

    for row in data_rows:
        cols = row.split('|')[1:-1]
        descriptor = cols[0].strip().lower()
        if descriptor.startswith('total operating expenses'):
            value_2018 = extract_number(cols[1])
            value_2016 = extract_number(cols[3])
            break

    if value_2018 is None or value_2016 is None:
        raise RuntimeError("Could not find values for total operating expenses")

    percent_change = (value_2018 - value_2016) / value_2016 * 100
    # Round to nearest whole percent
    percent_change_rounded = int(round(percent_change))

    answer = f"{percent_change_rounded}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()