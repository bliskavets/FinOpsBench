import argparse
import re


def extract_values_from_table(text):
    """Parse the markdown table inside *text* and return a mapping year -> value (int)."""
    lines = text.splitlines()
    header_years = None
    value_line = None

    # Locate the header line that contains the years
    for idx, line in enumerate(lines):
        if line.strip().startswith('|') and '2016' in line and '2015' in line:
            header_years = [m.group(1) for m in re.finditer(r'\|(\d{4})', line)]
            # Search forward for the first row that contains the dollar values
            for j in range(idx + 1, len(lines)):
                if '$' in lines[j]:
                    value_line = lines[j]
                    break
            break

    if header_years is None or value_line is None:
        raise ValueError('Failed to locate the markdown table with values.')

    # Extract the numeric values from the value line in the same order as years
    values = [int(m.group(1).replace(',', '')) for m in re.finditer(r'\$\s*([\d,]+)', value_line)]

    if len(header_years) != len(values):
        raise ValueError('Mismatch between number of years and values in the table.')

    return {int(year): val for year, val in zip(header_years, values)}


def compute_net_change(receivables):
    """Compute 2016 value minus 2015 value from the dict year->value."""
    required_years = {2016, 2015}
    if not required_years.issubset(receivables.keys()):
        raise ValueError('Table does not contain both 2015 and 2016 values.')
    return receivables[2016] - receivables[2015]


SCENARIO_TEXT = """
entergy new orleans , inc .
and subsidiaries management 2019s financial discussion and analysis entergy new orleans 2019s receivables from the money pool were as follows as of december 31 for each of the following years. .

----
Table:

|2016|2015|2014|2013|
|-|-|-|-|
|( in thousands )|( in thousands )|( in thousands )|( in thousands )|
|$ 14215|$ 15794|$ 442|$ 4737|
----

see note 4 to the financial statements for a description of the money pool .
entergy new orleans has a credit facility in the amount of $ 25 million scheduled to expire in november 2018 .
... (remaining scenario omitted for brevity in this string) ...
"""


def main():
    parser = argparse.ArgumentParser(description='Calculate net change in receivables from money pool between 2015 and 2016.')
    parser.add_argument('--output', required=True, help='Path to write the answer.')
    args = parser.parse_args()

    receivables = extract_values_from_table(SCENARIO_TEXT)
    net_change = compute_net_change(receivables)

    # Write the answer as a plain string
    with open(args.output, 'w') as f:
        f.write(str(net_change))


if __name__ == '__main__':
    main()
