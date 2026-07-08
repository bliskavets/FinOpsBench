import argparse
import re

# Scenario description table as multi-line string (taken from the prompt)
TABLE_STR = """
|state street corporation|$ 100|$ 49|$ 55|$ 58|$ 52|$ 61|
|s&p 500 index|100|63|80|92|94|109|
|s&p financial index|100|45|52|59|49|63|
"""

YEARS = [2007, 2008, 2009, 2010, 2011, 2012]


def parse_table(table_str):
    """Parses the markdown style table rows into a dict.
    Returns: dict mapping row name -> list of numeric values (floats).
    """
    data = {}
    for line in table_str.strip().splitlines():
        parts = [p.strip() for p in line.split('|') if p.strip()]
        if not parts:
            continue
        row_name, *values = parts
        clean_vals = []
        for val in values:
            # Strip dollar sign, commas, and spaces
            val_clean = re.sub(r'[^0-9.\-]', '', val)
            if val_clean == '':
                continue
            clean_vals.append(float(val_clean))
        data[row_name.lower()] = clean_vals
    return data


def compute_percentage(state_street_val, sp500_val):
    """Returns percentage rounded to nearest whole number as string with % sign."""
    percentage = (state_street_val / sp500_val) * 100
    rounded = int(round(percentage))
    return f"{rounded}%"


def main(output_path):
    table = parse_table(TABLE_STR)

    year_index = YEARS.index(2012)  # index position for 2012 values

    state_street_val = table['state street corporation'][year_index]
    sp500_val = table['s&p 500 index'][year_index]

    answer = compute_percentage(state_street_val, sp500_val)

    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='File to write the answer to.')
    args = parser.parse_args()
    main(args.output)