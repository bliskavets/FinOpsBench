import argparse
import re

SCENARIO = """
entergy texas , inc .
and subsidiaries management 2019s financial discussion and analysis also in addition to the contractual obligations , entergy texas has $ 7.2 million of unrecognized tax benefits and interest net of unused tax attributes and payments for which the timing of payments beyond 12 months cannot be reasonably estimated due to uncertainties in the timing of effective settlement of tax positions .
see note 3 to the financial statements for additional information regarding unrecognized tax benefits .
entergy 2019s utility supply plan initiative will continue to seek to transform its generation portfolio with new or repowered generation resources .
opportunities resulting from the supply plan initiative , including new projects or the exploration of alternative financing sources , could result in increases or decreases in the capital expenditure estimates given above .
the estimated capital expenditures are subject to periodic review and modification and may vary based on the ongoing effects of regulatory constraints , environmental compliance , market volatility , economic trends , business restructuring , changes in project plans , and the ability to access capital .
management provides more information on long-term debt and preferred stock maturities in notes 5 and 6 to the financial statements .
as a wholly-owned subsidiary , entergy texas pays dividends to entergy corporation from its earnings at a percentage determined monthly .
sources of capital entergy texas 2019s sources to meet its capital requirements include : internally generated funds ; cash on hand ; debt or preferred stock issuances ; and bank financing under new or existing facilities .
entergy texas may refinance , redeem , or otherwise retire debt prior to maturity , to the extent market conditions and interest and dividend rates are favorable .
all debt and common and preferred stock issuances by entergy texas require prior regulatory approval .
debt issuances are also subject to issuance tests set forth in its bond indentures and other agreements .
entergy texas has sufficient capacity under these tests to meet its foreseeable capital needs .
entergy texas 2019s receivables from or ( payables to ) the money pool were as follows as of december 31 for each of the following years: .

----
Table:

|2011|2010|2009|2008|
|-|-|-|-|
|( in thousands )|( in thousands )|( in thousands )|( in thousands )|
|$ 63191|$ 13672|$ 69317|( $ 50794 )|
----

see note 4 to the financial statements for a description of the money pool .
"""

def extract_receivables(text: str):
    """Extract the numeric values from the table and return them as a list of (value, is_negative)"""
    # Find the row that contains the dollar values. It is enclosed by pipes (|) and contains a $ sign.
    value_row_pattern = re.compile(r"\|[^\n]*\$[^\n]*\|", re.MULTILINE)
    match = value_row_pattern.search(text)
    if not match:
        raise ValueError("Could not locate the numeric row in the scenario text.")

    value_row = match.group(0)
    # Split by '|' and clean empty fragments
    raw_cells = [cell.strip() for cell in value_row.split('|') if cell.strip()]

    values = []
    for cell in raw_cells:
        # Detect negative by parentheses
        is_negative = '(' in cell and ')' in cell
        # Remove currency symbols, spaces, commas, parentheses
        cleaned = re.sub(r'[\$,() ]', '', cell)
        if not cleaned:
            continue
        try:
            num = int(cleaned)
        except ValueError:
            continue  # skip any non numeric column
        if is_negative:
            num = -num
        values.append(num)
    return values


def main():
    parser = argparse.ArgumentParser(description="Initial solution for the synthetic environment.")
    parser.add_argument('--output', required=True, help='Path to the output file')
    args = parser.parse_args()

    # Extract values from the scenario text
    values = extract_receivables(SCENARIO)

    # According to the specification, only positive numbers represent receivables; negative ones are payables.
    receivables = [v for v in values if v > 0]

    total_receivable_thousands = sum(receivables)  # values are already in thousands

    # The expected answer format is an integer string (in thousands).
    answer = str(total_receivable_thousands)

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()