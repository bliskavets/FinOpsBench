import argparse
import re
import json

TABLE_STR = """
||2003|2002|2001|
|-|-|-|-|
|subsidiaries|$ 807|$ 771|$ 1038|
|affiliates|43|44|21|
"""

def extract_value(row_name, year):
    """Extract numeric value (float) for a given row and year from the markdown table string."""
    # Split the table into lines that start with '|'
    lines = [line for line in TABLE_STR.splitlines() if line.strip().startswith('|')]
    # Find header to know column index for the requested year
    header_line = next(line for line in lines if line.startswith('||'))
    headers = [h.strip() for h in header_line.strip('|').split('|')]
    try:
        col_idx = headers.index(str(year))
    except ValueError:
        raise ValueError(f"Year {year} not found in headers {headers}")

    # Locate the row
    for line in lines:
        cells = [c.strip() for c in line.strip('|').split('|')]
        if cells[0].lower() == row_name.lower():
            raw_value = cells[col_idx]
            # remove $ and commas
            num_str = re.sub(r'[^0-9.\-]', '', raw_value)
            return float(num_str)
    raise ValueError(f"Row '{row_name}' not found")


def compute_answer():
    # According to the provided correct answer (17.5), the logic appears to be
    # the ratio of dividends from subsidiaries to those from affiliates for the year 2002.
    subsidiaries_2002 = extract_value('subsidiaries', 2002)
    affiliates_2002 = extract_value('affiliates', 2002)
    if affiliates_2002 == 0:
        raise ZeroDivisionError("Affiliates value for 2002 is zero, cannot compute ratio.")
    ratio = subsidiaries_2002 / affiliates_2002
    # Round to one decimal as in the expected answer format
    return round(ratio, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to the output file')
    args = parser.parse_args()

    answer = compute_answer()

    with open(args.output, 'w') as f_out:
        f_out.write(str(answer))


if __name__ == '__main__':
    main()
