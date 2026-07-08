import argparse, re, textwrap, sys

def extract_segment_net_sales(table_text):
    """Extracts segment net sales for 2009, 2008 and 2007 from the markdown table
    Returns a dict {year:int value:float}
    """
    # find the row that starts with segment net sales
    pattern_row = re.compile(r"\|\s*segment net sales\s*\|([^\n]+)")
    m = pattern_row.search(table_text)
    if not m:
        raise ValueError("Segment net sales row not found in table text")
    row_rest = m.group(1)
    # split by | and grab first three numeric cells (the table structure guarantees order 2009,2008,2007)
    cells = [c.strip() for c in row_rest.split('|')]
    # remove empty cells that may appear because of trailing pipes
    cells = [c for c in cells if c]
    values = []
    for c in cells:
        num_m = re.search(r"([0-9]+(?:\.[0-9]+)?)", c.replace(',', ''))
        if num_m:
            values.append(float(num_m.group(1)))
        if len(values) == 3:
            break
    if len(values) < 3:
        raise ValueError("Could not parse three year values for segment net sales")
    return {2009: values[0], 2008: values[1], 2007: values[2]}


def extract_segment_shares(scenario_text):
    """Extracts the 2009, 2008 and 2007 percentage shares that the segment's net sales represent of consolidated net sales.
       Returns a dict {year: share_float}
    """
    # Find the sentence that contains these three percentages.
    sentence = None
    for part in scenario_text.split('.'):
        part = part.strip()
        if 'represented' in part and 'consolidated' in part and 'net sales' in part:
            sentence = part
            break
    if not sentence:
        raise ValueError("Could not find the sentence with percentage shares")
    # Extract all percent numbers from that sentence
    percents = [int(x) for x in re.findall(r"(\d+)\s*%", sentence)]
    # We expect at least three numbers (there may be duplicates because of the parenthetical repeats like 32% ( 32 % ) )
    # We take the first occurrence of each distinct value, maintaining order.
    ordered_unique = []
    seen = set()
    for p in percents:
        if p not in seen:
            ordered_unique.append(p)
            seen.add(p)
        if len(ordered_unique) == 3:
            break
    if len(ordered_unique) < 3:
        raise ValueError("Could not extract three distinct percentage values")
    # According to the sentence order: 2009, 2008, 2007
    return {2009: ordered_unique[0]/100.0, 2008: ordered_unique[1]/100.0, 2007: ordered_unique[2]/100.0}


def compute_consolidated_growth(segment_sales, shares):
    """Computes growth of the proxy for consolidated net sales from 2007 to 2009 using
       the product of segment sales and its share value as described in the analysis.
       Returns growth in percentage and boolean indicating if it increased.
    """
    value_2007 = segment_sales[2007] * shares[2007]
    value_2009 = segment_sales[2009] * shares[2009]
    growth = (value_2009 - value_2007) / value_2007 * 100.0
    increased = growth > 0
    return increased, round(growth, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # The raw scenario and table strings exactly as provided in the problem statement
    scenario_text = textwrap.dedent("""
    management 2019s discussion and analysis of financial condition and results of operations in 2008 , sales to the segment 2019s top five customers represented approximately 45% ( 45 % ) of the segment 2019s net sales .
    the segment 2019s backlog was $ 2.3 billion at december 31 , 2008 , compared to $ 2.6 billion at december 31 , 2007 .
    in 2008 , our digital video customers significantly increased their purchases of the segment 2019s products and services , primarily due to increased demand for digital entertainment devices , particularly ip and hd/dvr devices .
    in february 2008 , the segment acquired the assets related to digital cable set-top products of zhejiang dahua digital technology co. , ltd and hangzhou image silicon ( known collectively as dahua digital ) , a developer , manufacturer and marketer of cable set-tops and related low-cost integrated circuits for the emerging chinese cable business .
    the acquisition helped the segment strengthen its position in the rapidly growing cable market in china .
    enterprise mobility solutions segment the enterprise mobility solutions segment designs , manufactures , sells , installs and services analog and digital two-way radios , wireless lan and security products , voice and data communications products and systems for private networks , wireless broadband systems and end-to-end enterprise mobility solutions to a wide range of customers , including government and public safety agencies ( which , together with all sales to distributors of two-way communication products , are referred to as the 2018 2018government and public safety market 2019 2019 ) , as well as retail , energy and utilities , transportation , manufacturing , healthcare and other commercial customers ( which , collectively , are referred to as the 2018 2018commercial enterprise market 2019 2019 ) .
    in 2009 , the segment 2019s net sales represented 32% ( 32 % ) of the company 2019s consolidated net sales , compared to 27% ( 27 % ) in 2008 and 21% ( 21 % ) in 2007 .
    years ended december 31 percent change ( dollars in millions ) 2009 2008 2007 2009 20142008 2008 20142007 .
    """)

    table_text = textwrap.dedent("""
    |( dollars in millions )|years ended december 31 2009|years ended december 31 2008|years ended december 31 2007|years ended december 31 2009 20142008|2008 20142007|
    |-|-|-|-|-|-|
    |segment net sales|$ 7008|$ 8093|$ 7729|( 13 ) % (  % )|5% ( 5 % )|
    |operating earnings|1057|1496|1213|( 29 ) % (  % )|23% ( 23 % )|
    """)

    segment_sales = extract_segment_net_sales(table_text)
    shares = extract_segment_shares(scenario_text)

    increased, growth_pct = compute_consolidated_growth(segment_sales, shares)

    answer = f"{'yes' if increased else 'no'} , {growth_pct}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()