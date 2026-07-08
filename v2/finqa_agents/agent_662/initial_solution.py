import argparse, re, json, sys, os

def extract_values(table_text):
    """Parse markdown table and return dict of row -> list of values for 2016,2015,2014"""
    rows = {}
    lines = [l.strip() for l in table_text.splitlines() if l.strip()]
    # find header and delimiter indices
    for line in lines:
        if line.startswith("|") and "2016" in line and "2015" in line and "2014" in line:
            header_line_index = lines.index(line)
            break
    else:
        raise ValueError("Header not found")
    # Data starts after delimiter (header_line_index+2)
    for line in lines[header_line_index+2:]:
        if not line.startswith("|"):  # stop when leaving table
            break
        parts = [p.strip() for p in line.strip('|').split('|')]
        if len(parts) < 4:
            continue
        row_name = parts[0].lower()
        vals = parts[1:4]
        rows[row_name] = vals
    return rows

def clean_number(val):
    # remove $ , commas, parentheses, potential text
    val = val.strip()
    # handle cases like "$ 1055.8"
    val = val.replace('$','')
    # take leading numeric (including negative and decimal)
    m = re.search(r"-?\d+\.?\d*", val)
    if not m:
        raise ValueError(f"No numeric value found in {val}")
    return float(m.group(0))

def main():
    scenario_description = """
    investing activities for the year ended 30 september 2016 , cash used for investing activities was $ 972.0 , driven by capital expenditures for plant and equipment of $ 1055.8 .
    proceeds from the sale of assets and investments of $ 85.5 was primarily driven by the receipt of $ 30.0 for our rights to a corporate aircraft that was under construction , $ 15.9 for the sale of our 20% ( 20 % ) equity investment in daido air products electronics , inc. , and $ 14.9 for the sale of a wholly owned subsidiary located in wuhu , china .
    for the year ended 30 september 2015 , cash used for investing activities was $ 1250.5 , primarily capital expenditures for plant and equipment .
    on 30 december 2014 , we acquired our partner 2019s equity ownership interest in a liquefied atmospheric industrial gases production joint venture in north america which increased our ownership from 50% ( 50 % ) to 100% ( 100 % ) .
    refer to note 6 , business combination , to the consolidated financial statements for additional information .
    for the year ended 30 september 2014 , cash used for investing activities was $ 1316.5 , primarily capital expenditures for plant and equipment .
    refer to the capital expenditures section below for additional detail .
    capital expenditures capital expenditures are detailed in the following table: .

    ----
    Table:

    ||2016|2015|2014|
    |-|-|-|-|
    |additions to plant and equipment|$ 1055.8|$ 1265.6|$ 1362.7|
    |acquisitions less cash acquired|2014|34.5|2014|
    |investments in and advances to unconsolidated affiliates|2014|4.3|-2.0 ( 2.0 )|
    |capital expenditures on a gaap basis|$ 1055.8|$ 1304.4|$ 1360.7|
    |capital lease expenditures ( a )|27.2|95.6|202.4|
    |purchase of noncontrolling interests in a subsidiary ( a )|2014|278.4|.5|
    |capital expenditures on a non-gaap basis|$ 1083.0|$ 1678.4|$ 1563.6|
    ----
    """

    # Extract the markdown table between first and second '----'
    table_match = re.search(r"----\s*Table:(.*?)----", scenario_description, re.S)
    if not table_match:
        raise ValueError("Table not found in scenario description")
    table_text = table_match.group(1)
    rows = extract_values(table_text)

    key = 'capital expenditures on a gaap basis'
    if key not in rows:
        raise ValueError("Required row not in table")
    val2016 = clean_number(rows[key][0])
    val2015 = clean_number(rows[key][1])

    decrease_pct = (val2015 - val2016) / val2015 * 100
    answer = f"{decrease_pct:.2f}%"

    # output handling
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()