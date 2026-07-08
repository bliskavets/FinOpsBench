import argparse, re, json, sys

def extract_per_diluted_share_adjusted(table_text):
    """Return dict year->value for per diluted share as adjusted"""
    # Find the line that contains the key row
    target_line = None
    for line in table_text.splitlines():
        # remove leading/trailing spaces
        if 'per diluted share as adjusted' in line.lower():
            target_line = line
            break
    if target_line is None:
        raise ValueError('Row for per diluted share as adjusted not found')

    # Split by '|', remove empty tokens and whitespace
    cells = [c.strip() for c in target_line.split('|') if c.strip()]
    # Expected pattern: description, 2010 value, 2009 value, 2008 value
    if len(cells) < 4:
        raise ValueError('Unexpected table format for the target row')

    description, val_2010, val_2009, *rest = cells

    # Convert to float, strip non-numeric characters (e.g., $)
    def to_float(x):
        m = re.search(r'[-+]?\d*\.?\d+', x.replace(',', ''))
        if not m:
            raise ValueError(f'Cannot parse numeric value from "{x}"')
        return float(m.group())

    return {2010: to_float(val_2010), 2009: to_float(val_2009)}


def calculate_percentage_change(old, new):
    return (new - old) / old * 100.0


def main():
    parser = argparse.ArgumentParser(description='Compute answer and write to output file')
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    # Multiline string of the markdown table as provided in the scenario
    table_text = """
|( $ in millions except per share amounts )|2010|2009|2008|
|-|-|-|-|
|net earnings attributable to ball corporation as reported|$ 468.0|$ 387.9|$ 319.5|
|discontinued operations net of tax|74.9|2.2|-4.6 ( 4.6 )|
|business consolidation activities net of tax|-9.3 ( 9.3 )|13.0|27.1|
|gains and equity earnings related to acquisitions net of tax|-105.9 ( 105.9 )|2212|2212|
|gain on dispositions net of tax|2212|-30.7 ( 30.7 )|-4.4 ( 4.4 )|
|debt refinancing costs net of tax|5.3|2212|2212|
|adjusted net earnings|$ 433.0|$ 372.4|$ 337.6|
|per diluted share from continuing operations as reported|$ 2.96|$ 2.05|$ 1.62|
|per diluted share as adjusted|2.36|1.96|1.74|
"""

    values = extract_per_diluted_share_adjusted(table_text)
    pct_change = calculate_percentage_change(values[2009], values[2010])

    # Round to nearest whole percent as in expected answer
    pct_change_rounded = round(pct_change)
    answer = f"{pct_change_rounded}%"

    # write answer
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()