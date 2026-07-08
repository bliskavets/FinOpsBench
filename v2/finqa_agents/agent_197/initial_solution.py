import argparse
import re
from pathlib import Path

def parse_table(table_str):
    """Parse markdown table string into list of dicts."""
    lines = [l.strip() for l in table_str.strip().splitlines() if l.strip()]
    # find header line (first line starting with | and containing non-dash second line)
    header_line = None
    for i, l in enumerate(lines):
        if l.startswith('|') and not set(l.replace('|','').strip()) <= {'-'}:
            header_line = i
            break
    if header_line is None:
        raise ValueError('Header not found')
    headers = [h.strip() for h in lines[header_line].strip('|').split('|')]
    # next line is separator, skip
    data_start = header_line + 2
    items = []
    for l in lines[data_start:]:
        if not l.startswith('|'):
            continue
        cells = [c.strip() for c in l.strip('|').split('|')]
        # pad if missing
        while len(cells) < len(headers):
            cells.append('')
        items.append(dict(zip(headers, cells)))
    return items


def main(output_path: Path):
    table_str = """
|power plant|market|inserviceyear|acquired|location|capacity-reactor type|licenseexpirationdate|
|-|-|-|-|-|-|-|
|pilgrim|is0-ne|1972|july 1999|plymouth ma|688 mw - boiling water|2012|
|fitzpatrick|nyiso|1975|nov . 2000|oswego ny|838 mw - boiling water|2034|
|indian point 3|nyiso|1976|nov . 2000|buchanan ny|1041 mw - pressurized water|2015|
|indian point 2|nyiso|1974|sept . 2001|buchanan ny|1028 mw - pressurized water|2013|
|vermont yankee|is0-ne|1972|july 2002|vernon vt|605 mw - boiling water|2032|
|palisades|miso|1971|apr . 2007|south haven mi|811 mw - pressurized water|2031|
"""
    rows = parse_table(table_str)
    pilgrim_row = next((row for row in rows if row['power plant'].strip().lower() == 'pilgrim'), None)
    if not pilgrim_row:
        raise ValueError('Pilgrim row not found')
    # Extract years
    acquired_year_match = re.search(r'(19|20)\d{2}', pilgrim_row['acquired'])
    if not acquired_year_match:
        raise ValueError('Acquired year not found')
    acquired_year = int(acquired_year_match.group())
    license_year_match = re.search(r'(19|20)\d{2}', pilgrim_row['licenseexpirationdate'])
    if not license_year_match:
        raise ValueError('License expiration year not found')
    license_year = int(license_year_match.group())
    lease_length = license_year - acquired_year
    answer = str(lease_length)
    output_path.write_text(answer)

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=str, required=True)
    args = parser.parse_args()
    main(Path(args.output))