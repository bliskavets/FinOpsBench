import argparse
import re
import statistics

def extract_values_from_table(scenario_text):
    """Extract the 2014 and 2013 December 31 values (in millions) from the markdown table
    that appears in the scenario text. Returns a list with the numeric values for
    2014 and 2013 respectively.
    """
    # Locate the table portion – it starts with a pipe followed by the header
    lines = scenario_text.splitlines()
    table_lines = []
    inside_table = False
    for line in lines:
        if line.strip().startswith('|in millions'):
            inside_table = True
        if inside_table:
            if line.strip().startswith('|'):
                table_lines.append(line.strip())
            # table ends once we encounter a non-table line after starting
            elif inside_table:
                break
    # Search for the row that starts with |december 31|
    dec_row = None
    for tl in table_lines:
        # remove leading/trailing whitespace
        if tl.lower().startswith('|december 31'):
            dec_row = tl
            break
    if dec_row is None:
        raise ValueError("Could not find December 31 row in the table.")

    # Split by '|' and clean tokens
    tokens = [t.strip() for t in dec_row.split('|') if t.strip()]
    # tokens should now look like ['december 31', '$ 35', '$ 33']
    # Extract numeric values using regex
    values = []
    for tok in tokens[1:]:
        match = re.search(r"(-?\d+(?:\.\d+)?)", tok.replace(',', ''))
        if match:
            values.append(float(match.group(1)))
        else:
            raise ValueError(f"Could not parse numeric value from token '{tok}'.")
    if len(values) != 2:
        raise ValueError("Expected exactly two numeric values for 2014 and 2013.")
    return values  # [2014_value, 2013_value]


def compute_average(values):
    """Return arithmetic mean of the list of numeric values."""
    return statistics.mean(values)


def main():
    parser = argparse.ArgumentParser(description="Compute average balance for commercial mortgage recourse obligations.")
    parser.add_argument('--output', required=True, help='Path to the output file where the answer will be written.')
    args = parser.parse_args()

    # The scenario text (including the markdown table)
    scenario_text = """
visa indemnification our payment services business issues and acquires credit and debit card transactions through visa u.s.a .
inc .
card association or its affiliates ( visa ) .
in october 2007 , visa completed a restructuring and issued shares of visa inc .
common stock to its financial institution members ( visa reorganization ) in contemplation of its initial public offering ( ipo ) .
as part of the visa reorganization , we received our proportionate share of class b visa inc .
common stock allocated to the u.s .
members .
prior to the ipo , the u.s .
members , which included pnc , were obligated to indemnify visa for judgments and settlements related to certain specified litigation .
as a result of the acquisition of national city , we became party to judgment and loss sharing agreements with visa and certain other banks .
the judgment and loss sharing agreements were designed to apportion financial responsibilities arising from any potential adverse judgment or negotiated settlements related to the specified litigation .
in september 2014 , visa funded $ 450 million into its litigation escrow account and reduced the conversion rate of visa b to a shares .
we continue to have an obligation to indemnify visa for judgments and settlements for the remaining specified litigation .
recourse and repurchase obligations as discussed in note 2 loan sale and servicing activities and variable interest entities , pnc has sold commercial mortgage , residential mortgage and home equity loans/ lines of credit directly or indirectly through securitization and loan sale transactions in which we have continuing involvement .
one form of continuing involvement includes certain recourse and loan repurchase obligations associated with the transferred assets .
commercial mortgage loan recourse obligations we originate and service certain multi-family commercial mortgage loans which are sold to fnma under fnma 2019s delegated underwriting and servicing ( dus ) program .
we participated in a similar program with the fhlmc .
under these programs , we generally assume up to a one-third pari passu risk of loss on unpaid principal balances through a loss share arrangement .
at december 31 , 2014 and december 31 , 2013 , the unpaid principal balance outstanding of loans sold as a participant in these programs was $ 12.3 billion and $ 11.7 billion , respectively .
the potential maximum exposure under the loss share arrangements was $ 3.7 billion at december 31 , 2014 and $ 3.6 billion at december 31 , 2013 .
we maintain a reserve for estimated losses based upon our exposure .
the reserve for losses under these programs totaled $ 35 million and $ 33 million as of december 31 , 2014 and december 31 , 2013 , respectively , and is included in other liabilities on our consolidated balance sheet .
if payment is required under these programs , we would not have a contractual interest in the collateral underlying the mortgage loans on which losses occurred , although the value of the collateral is taken into account in determining our share of such losses .
our exposure and activity associated with these recourse obligations are reported in the corporate & institutional banking segment .
table 150 : analysis of commercial mortgage recourse obligations .

----
Table:

|in millions|2014|2013|
|-|-|-|
|january 1|$ 33|$ 43|
|reserve adjustments net|2|-9 ( 9 )|
|losses 2013 loan repurchases and settlements||-1 ( 1 )|
|december 31|$ 35|$ 33|
----

residential mortgage loan and home equity loan/ line of credit repurchase obligations while residential mortgage loans are sold on a non-recourse basis , we assume certain loan repurchase obligations associated with mortgage loans we have sold to investors .
these loan repurchase obligations primarily relate to situations where pnc is alleged to have breached certain origination covenants and representations and warranties made to purchasers of the loans in the respective purchase and sale agreements .
repurchase obligation activity associated with residential mortgages is reported in the residential mortgage banking segment .
in the fourth quarter of 2013 , pnc reached agreements with both fnma and fhlmc to resolve their repurchase claims with respect to loans sold between 2000 and 2008 .
pnc paid a total of $ 191 million related to these settlements .
pnc 2019s repurchase obligations also include certain brokered home equity loans/lines of credit that were sold to a limited number of private investors in the financial services industry by national city prior to our acquisition of national city .
pnc is no longer engaged in the brokered home equity lending business , and our exposure under these loan repurchase obligations is limited to repurchases of loans sold in these transactions .
repurchase activity associated with brokered home equity loans/lines of credit is reported in the non-strategic assets portfolio segment .
214 the pnc financial services group , inc .
2013 form 10-k .
"""

    # Extract December 31 balances for 2014 and 2013
    values = extract_values_from_table(scenario_text)

    # Compute the average
    average_value = compute_average(values)

    # The expected answer needs to be an integer (34) according to the example.
    # We'll round to nearest whole number.
    answer_str = str(int(round(average_value)))

    # Write the answer to the output file
    with open(args.output, 'w', encoding='utf-8') as f:
        f.write(answer_str)


if __name__ == '__main__':
    main()
