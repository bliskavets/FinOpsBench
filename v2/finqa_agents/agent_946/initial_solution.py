import argparse, re, json, sys, os

def extract_table_block(text):
    """Extract the markdown table between the ---- delimiters."""
    # find the part between first 'Table:' marker and subsequent '----' end
    pattern = r"Table:\s*\n(.*?)----"  # non-greedy capture until ---- on separate line
    m = re.search(pattern, text, re.S)
    if m:
        return m.group(1)
    else:
        return ""

def parse_markdown_table(md_table):
    """Return list of rows (each row list of cells) from markdown table text."""
    lines = [ln.strip() for ln in md_table.splitlines() if ln.strip()]
    # eliminate separator line (with |-|-| etc.)
    rows = []
    for ln in lines:
        if re.match(r"^\|?\s*-+\s*\|", ln):
            continue  # separator line
        # ensure line starts and ends with | for consistent splitting
        if not ln.startswith('|'):
            ln = '|' + ln
        if not ln.endswith('|'):
            ln = ln + '|'
        parts = [cell.strip() for cell in ln.strip('|').split('|')]
        rows.append(parts)
    return rows

def main(output_path):
    scenario_text = """
    apple inc .
    | 2018 form 10-k | 20 company stock performance the following graph shows a comparison of cumulative total shareholder return , calculated on a dividend-reinvested basis , for the company , the s&p 500 index , the s&p information technology index and the dow jones u.s .
    technology supersector index for the five years ended september 29 , 2018 .
    the graph assumes $ 100 was invested in each of the company 2019s common stock , the s&p 500 index , the s&p information technology index and the dow jones u.s .
    technology supersector index as of the market close on september 27 , 2013 .
    note that historic stock price performance is not necessarily indicative of future stock price performance .
    * $ 100 invested on september 27 , 2013 in stock or index , including reinvestment of dividends .
    data points are the last day of each fiscal year for the company 2019s common stock and september 30th for indexes .
    copyright a9 2018 standard & poor 2019s , a division of s&p global .
    all rights reserved .
    copyright a9 2018 s&p dow jones indices llc , a division of s&p global .
    all rights reserved .
    september september september september september september .

    ----
    Table:

    ||september2013|september2014|september2015|september2016|september2017|september2018|
    |-|-|-|-|-|-|-|
    |apple inc .|$ 100|$ 149|$ 173|$ 174|$ 242|$ 359|
    |s&p 500 index|$ 100|$ 120|$ 119|$ 137|$ 163|$ 192|
    |s&p information technology index|$ 100|$ 129|$ 132|$ 162|$ 209|$ 275|
    |dow jones u.s . technology supersector index|$ 100|$ 130|$ 130|$ 159|$ 203|$ 266|
    ----
    .
    """

    md_table = extract_table_block(scenario_text)
    if not md_table:
        raise ValueError("Failed to extract table from scenario text")

    rows = parse_markdown_table(md_table)
    # header row is at index 0, subsequent rows are data
    headers = rows[0]
    target_year_col = None
    for idx, h in enumerate(headers):
        if h.strip().lower().startswith('september2018'):
            target_year_col = idx
            break
    if target_year_col is None:
        raise ValueError("September2018 column not found")

    apple_row = None
    for row in rows[1:]:
        if row[0].strip().lower() == 'apple inc .':
            apple_row = row
            break
    if apple_row is None:
        raise ValueError("Apple row not found in table")

    value_cell = apple_row[target_year_col]
    # remove $ and spaces and commas
    cleaned = re.sub(r"[^0-9.]", "", value_cell)
    if not cleaned:
        raise ValueError("Could not parse numerical value from cell: %s" % value_cell)
    final_value = float(cleaned)

    # initial investment assumed $100 per scenario
    cumulative_return_pct = final_value - 100.0  # since (359-100)/100*100
    # Format as integer percentage
    answer = f"{int(round(cumulative_return_pct))}%"

    with open(output_path, 'w', encoding='utf-8') as f_out:
        f_out.write(answer)

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='File to write the answer')
    args = parser.parse_args()
    main(args.output)
