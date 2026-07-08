import argparse
import re

SCENARIO = r"""
system energy resources , inc .
management 2019s financial discussion and analysis also in addition to the contractual obligations , system energy has $ 382.3 million of unrecognized tax benefits and interest net of unused tax attributes and payments for which the timing of payments beyond 12 months cannot be reasonably estimated due to uncertainties in the timing of effective settlement of tax positions .
see note 3 to the financial statements for additional information regarding unrecognized tax benefits .
in addition to routine spending to maintain operations , the planned capital investment estimate includes specific investments and initiatives such as the nuclear fleet operational excellence initiative , as discussed below in 201cnuclear matters , 201d and plant improvements .
as a wholly-owned subsidiary , system energy dividends its earnings to entergy corporation at a percentage determined monthly .
sources of capital system energy 2019s sources to meet its capital requirements include : 2022 internally generated funds ; 2022 cash on hand ; 2022 debt issuances ; and 2022 bank financing under new or existing facilities .
system energy may refinance , redeem , or otherwise retire debt prior to maturity , to the extent market conditions and interest and dividend rates are favorable .
all debt and common stock issuances by system energy require prior regulatory approval .
debt issuances are also subject to issuance tests set forth in its bond indentures and other agreements .
system energy has sufficient capacity under these tests to meet its foreseeable capital needs .
system energy 2019s receivables from the money pool were as follows as of december 31 for each of the following years. .

----
Table:

|2016|2015|2014|2013|
|-|-|-|-|
|( in thousands )|( in thousands )|( in thousands )|( in thousands )|
|$ 33809|$ 39926|$ 2373|$ 9223|
----

see note 4 to the financial statements for a description of the money pool .
the system energy nuclear fuel company variable interest entity has a credit facility in the amount of $ 120 million scheduled to expire in may 2019 .
as of december 31 , 2016 , $ 66.9 million in letters of credit were outstanding under the credit facility to support a like amount of commercial paper issued by the system energy nuclear fuel company variable interest entity .
see note 4 to the financial statements for additional discussion of the variable interest entity credit facility .
system energy obtained authorizations from the ferc through october 2017 for the following : 2022 short-term borrowings not to exceed an aggregate amount of $ 200 million at any time outstanding ; 2022 long-term borrowings and security issuances ; and 2022 long-term borrowings by its nuclear fuel company variable interest entity .
see note 4 to the financial statements for further discussion of system energy 2019s short-term borrowing limits. .
"""


def extract_money_pool_values(text: str):
    """Parse the table embedded in the scenario text and return a dict year->amount (int, in thousands)."""
    # Look for the table section bounded by ---- lines
    table_lines = []
    in_table = False
    for line in text.splitlines():
        if 'Table:' in line:
            # next lines constitute the table until next '----' or blank line
            in_table = True
            continue
        if in_table:
            # stop if another boundary appears
            if line.strip().startswith('----'):
                break
            if line.strip():
                table_lines.append(line.strip())
    if not table_lines:
        raise ValueError('Table not found in text')

    # The last non-separator row that contains amounts starts with '|$'
    amounts_line = None
    for l in table_lines[::-1]:
        if re.search(r'\$ *[0-9]', l):
            amounts_line = l
            break
    if amounts_line is None:
        raise ValueError('Amounts row not found')

    # Split by '|' and clean
    parts = [p.strip() for p in amounts_line.split('|') if p.strip()]
    # Now parts look like ['$ 33809', '$ 39926', '$ 2373', '$ 9223']
    amounts = [int(re.sub(r'[^0-9]', '', p)) for p in parts]

    # The header row (first in table_lines) gives the corresponding years order
    header_parts = [p.strip() for p in table_lines[0].split('|') if p.strip()]
    years = [int(p) for p in header_parts]

    if len(years) != len(amounts):
        raise ValueError('Mismatch between years and amounts')

    return dict(zip(years, amounts))


def compute_combined_balance(year_amounts, start_year=2013, end_year=2016):
    """Sum the balances from start_year to end_year inclusive."""
    return sum(v for y, v in year_amounts.items() if start_year <= y <= end_year)


def main():
    parser = argparse.ArgumentParser(description="Compute combined balance for money pool receivables (in thousands)")
    parser.add_argument('--output', required=True, help='File to write the answer into')
    args = parser.parse_args()

    year_amounts = extract_money_pool_values(SCENARIO)
    combined_balance = compute_combined_balance(year_amounts, 2013, 2016)

    with open(args.output, 'w') as f:
        f.write(str(combined_balance))


if __name__ == '__main__':
    main()