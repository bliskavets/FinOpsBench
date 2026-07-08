import argparse, re, sys, textwrap

def extract_table_and_compute(text: str) -> float:
    """Parse the markdown-style table contained in *text* and
    compute the % change from low to high for the 2004 'quarter ended june 30'.
    """
    lines = [ln.strip() for ln in text.splitlines()]

    # isolate only the table lines that start with '|' (markdown table rows)
    table_rows = [ln for ln in lines if ln.startswith('|')]
    if not table_rows:
        raise ValueError("No markdown rows detected in supplied text.")

    # we will parse rows; maintain current year while walking through rows
    current_year = None
    target_high = target_low = None

    for row in table_rows:
        # remove leading & trailing '|', then split
        cols = [col.strip() for col in row.strip('|').split('|')]
        if not cols:
            continue
        # header rows (---) – skip
        if all(re.fullmatch(r'-+', c) for c in cols):
            continue

        # Year identifier row: first cell is 4 digits
        if re.fullmatch(r'\d{4}', cols[0]):
            current_year = cols[0]
            continue

        # Data row: expecting pattern like 'quarter ended june 30'
        if current_year == '2004' and 'quarter ended june 30' in cols[0].lower():
            # Extract numeric values from high / low columns
            def to_float(s: str) -> float:
                m = re.search(r'([0-9]+(?:\.[0-9]+)?)', s.replace(',', ''))
                if not m:
                    raise ValueError(f"No numeric part in '{s}'")
                return float(m.group(1))

            high = to_float(cols[1])
            low = to_float(cols[2])
            target_high, target_low = high, low
            break  # we found the needed row

    if target_high is None or target_low is None:
        raise ValueError("Could not locate the required row in the table.")

    pct_change = (target_high - target_low) / target_low * 100
    # Round to one decimal place as in the expected answer format
    return round(pct_change, 1)


def main():
    parser = argparse.ArgumentParser(description="Compute percentage change from low to high for quarter ended June 30, 2004.")
    parser.add_argument('--output', required=True, help='path to write the answer string')
    args = parser.parse_args()

    # The scenario description including the table (for this synthetic environment we embed it directly).
    scenario_text = textwrap.dedent("""
    part ii item 5 .
    market for registrant 2019s common equity , related stockholder matters and issuer purchases of equity securities the following table presents reported quarterly high and low per share sale prices of our class a common stock on the new york stock exchange ( nyse ) for the years 2004 and 2003. .
    
    ----
    Table:
    
    |2004|high|low|
    |-|-|-|
    |quarter ended march 31|$ 13.12|$ 9.89|
    |quarter ended june 30|16.00|11.13|
    |quarter ended september 30|15.85|13.10|
    |quarter ended december 31|18.75|15.19|
    |2003|high|low|
    |quarter ended march 31|$ 5.94|$ 3.55|
    |quarter ended june 30|9.90|5.41|
    |quarter ended september 30|11.74|8.73|
    |quarter ended december 31|12.00|9.59|
    ----
    """)

    pct_change = extract_table_and_compute(scenario_text)
    answer = f"{pct_change}%"

    with open(args.output, 'w', encoding='utf-8') as f_out:
        f_out.write(answer)


if __name__ == '__main__':
    main()