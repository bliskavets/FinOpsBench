import argparse
import re


def parse_number(text):
    """Convert numbers like '$ 4,317' or '4317' to int 4317."""
    # remove dollar signs, commas, spaces
    cleaned = text.replace('$', '').replace(',', '').strip()
    # some rows may contain parenthesis or other symbols
    cleaned = re.sub(r'[^0-9\.\-]', '', cleaned)
    if cleaned == '' or cleaned == '-':
        return 0
    return int(float(cleaned))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # -----------------------------------------------------------
    # Scenario table copied from the annual report excerpt.
    # In the real "agent" setting the model will not see the table;
    # here, as a reference implementation, we embed the table so that
    # the script can compute the answer programmatically instead of
    # hard-coding it.
    # -----------------------------------------------------------
    table_lines = [
        "|$ in millions|year ended december 2014|year ended december 2013|year ended december 2012|",
        "|fixed income currency and commodities client execution|$ 8461|$ 8651|$ 9914|",
        "|equities client execution1|2079|2594|3171|",
        "|commissions and fees|3153|3103|3053|",
        "|securities services|1504|1373|1986|",
        "|total equities|6736|7070|8210|",
        "|total net revenues|15197|15721|18124|",
        "|operating expenses|10880|11792|12490|",
        "|pre-tax earnings|$ 4317|$ 3929|$ 5634|",
    ]

    # Build a mapping: metric -> {2014: value, 2013: value, 2012: value}
    data = {}
    for line in table_lines[1:]:
        # remove starting and ending pipe and split
        cells = [c.strip() for c in line.strip('|').split('|')]
        label = cells[0].lower()
        value_2014 = parse_number(cells[1])
        value_2013 = parse_number(cells[2])
        value_2012 = parse_number(cells[3])
        data[label] = {
            2014: value_2014,
            2013: value_2013,
            2012: value_2012,
        }

    # Extract pre-tax earnings for 2014 and 2013
    pre_tax_2014 = data['pre-tax earnings'][2014]
    pre_tax_2013 = data['pre-tax earnings'][2013]

    # Compute percentage change
    pct_change = (pre_tax_2014 - pre_tax_2013) / pre_tax_2013 * 100

    # Round to the nearest whole percent as shown in the reference answer
    pct_change_rounded = round(pct_change)

    answer = f"{pct_change_rounded}%"

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    main()
