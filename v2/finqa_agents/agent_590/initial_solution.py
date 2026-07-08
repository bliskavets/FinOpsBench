import argparse, re, sys, textwrap

SCENARIO = textwrap.dedent("""
corporate corporate expenses in 2016 benefited from the absence of transaction costs associated with the norcraft acquisition ( $ 15.1 million in 2015 ) .
this benefit was offset by higher employee-related costs and lower defined benefit plan income .
( in millions ) 2016 2015 .

----
Table:

|( in millions )|2016|2015|
|-|-|-|
|general and administrative expense|$ -80.9 ( 80.9 )|$ -70.1 ( 70.1 )|
|defined benefit plan income|2.9|6.1|
|defined benefit plan recognition of actuarial losses|-1.9 ( 1.9 )|-2.5 ( 2.5 )|
|norcraft transaction costs ( a )|2014|-15.1 ( 15.1 )|
|total corporate expenses|$ -79.9 ( 79.9 )|$ -81.6 ( 81.6 )|
----

( a ) represents external costs directly related to the acquisition of norcraft and primarily includes expenditures for banking , legal , accounting and other similar services .
""")

def extract_table_section(scenario: str):
    """Return the markdown table part of the scenario."""
    pattern = r"\|\( in millions \)[\s\S]*?----"
    m = re.search(pattern, scenario)
    if m:
        table_text = m.group(0)
        # remove trailing '----'
        table_text = table_text.rstrip('-').rstrip()
        return table_text
    raise ValueError("Table section not found.")

def parse_markdown_table(table_md: str):
    """Parse the simple markdown table into list-of-rows (list of lists of str)."""
    lines = [ln.strip() for ln in table_md.strip().splitlines() if ln.strip()]
    # keep only lines that start with '|'
    lines = [ln for ln in lines if ln.startswith('|')]
    # drop the separator line (with dashes)
    content_lines = [ln for ln in lines if not re.match(r"^\|[- ]+\|", ln)]
    rows = []
    for ln in content_lines:
        parts = [p.strip() for p in ln.strip('|').split('|')]
        rows.append(parts)
    return rows

def get_numeric(value_str: str):
    """Extract the first occurring number (float) in the value string."""
    m = re.search(r"-?\d+\.\d+", value_str)
    if not m:
        m = re.search(r"-?\d+", value_str)
    if not m:
        raise ValueError(f"No numeric value found in '{value_str}'")
    return float(m.group(0))

def compute_percentage_growth(old: float, new: float):
    if old == 0:
        raise ZeroDivisionError("Old value is zero, cannot compute growth.")
    return ((new - old) / abs(old)) * 100.0

def main(output_path):
    table_section = extract_table_section(SCENARIO)
    rows = parse_markdown_table(table_section)
    # find the row for G&A expense
    ga_row = None
    for row in rows:
        if row[0].lower().startswith('general and administrative expense'):
            ga_row = row
            break
    if ga_row is None:
        raise ValueError("General and administrative expense row not found.")
    # row structure: [label, 2016, 2015]
    value_2016 = get_numeric(ga_row[1])
    value_2015 = get_numeric(ga_row[2])
    # use absolute magnitude (expenses usually negative in accounting presentation)
    value_2016 = abs(value_2016)
    value_2015 = abs(value_2015)
    pct_growth = compute_percentage_growth(value_2015, value_2016)
    # Round to one decimal place as in expected answer 15.4%
    answer = f"{pct_growth:.1f}%"
    # write to output file
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute percentage growth in G&A expense from 2015 to 2016.")
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()
    main(args.output)
