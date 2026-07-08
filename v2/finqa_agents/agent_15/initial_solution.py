import argparse, re, json, sys, textwrap

def extract_values(text):
    # Locate the markdown table
    table_start = None
    table_end = None
    lines = textwrap.dedent(text).splitlines()
    for i, line in enumerate(lines):
        if line.strip().lower().startswith('table:'):
            table_start = i + 1  # the next line after 'Table:'
        elif table_start is not None and line.strip().startswith('----'):
            table_end = i
            break
    if table_start is None or table_end is None:
        raise ValueError("Table not found in the text")

    table_lines = lines[table_start:table_end]
    labor_value = None
    total_value = None
    # regex to capture numbers like $ 1733 or 2640
    val_pattern = re.compile(r"\$?\s*([0-9,.]+)")

    for row in table_lines:
        row = row.strip().strip('|').strip()
        if not row or row.startswith('-'):
            continue  # skip header dividers
        parts = [p.strip() for p in row.split('|') if p.strip()]
        if len(parts) < 2:
            continue
        name, value_str = parts[0].lower(), parts[1]
        m = val_pattern.search(value_str)
        if not m:
            continue
        value = float(m.group(1).replace(',', ''))
        if 'labor-related deemed claim' in name:
            labor_value = value
        elif 'total reorganization items net' in name:
            total_value = value
    if labor_value is None or total_value is None:
        raise ValueError("Required values not found in table")
    return labor_value, total_value


def compute_percentage(labor, total):
    return round(labor / total * 100, 1)


def main(output_path):
    scenario_text = """
    table of contents interest expense , net of capitalized interest decreased $ 129 million , or 18.1% ( 18.1 % ) , in 2014 from the 2013 period primarily due to a $ 63 million decrease in special charges recognized period-over-period as further described below , as well as refinancing activities that resulted in $ 65 million less interest expense recognized in 2014 .
    in 2014 , american recognized $ 29 million of special charges relating to non-cash interest accretion on bankruptcy settlement obligations .
    in 2013 , american recognized $ 48 million of special charges relating to post-petition interest expense on unsecured obligations pursuant to the plan and penalty interest related to american 2019s 10.5% ( 10.5 % ) secured notes and 7.50% ( 7.50 % ) senior secured notes .
    in addition , in 2013 american recorded special charges of $ 44 million for debt extinguishment costs incurred as a result of the repayment of certain aircraft secured indebtedness , including cash interest charges and non-cash write offs of unamortized debt issuance costs .
    as a result of the 2013 refinancing activities and the early extinguishment of american 2019s 7.50% ( 7.50 % ) senior secured notes in 2014 , american recognized $ 65 million less interest expense in 2014 as compared to the 2013 period .
    other nonoperating expense , net of $ 153 million in 2014 consisted principally of net foreign currency losses of $ 92 million and early debt extinguishment charges of $ 48 million .
    other nonoperating expense , net of $ 84 million in 2013 consisted principally of net foreign currency losses of $ 55 million and early debt extinguishment charges of $ 29 million .
    other nonoperating expense , net increased $ 69 million , or 81.0% ( 81.0 % ) , during 2014 primarily due to special charges recognized as a result of early debt extinguishment and an increase in foreign currency losses driven by the strengthening of the u.s .
    dollar in foreign currency transactions , principally in latin american markets .
    american recorded a $ 43 million special charge for venezuelan foreign currency losses in 2014 .
    see part ii , item 7a .
    quantitative and qualitative disclosures about market risk for further discussion of our cash held in venezuelan bolivars .
    in addition , american 2019s nonoperating special items included $ 48 million in special charges in the 2014 primarily related to the early extinguishment of american 2019s 7.50% ( 7.50 % ) senior secured notes and other indebtedness .
    reorganization items , net reorganization items refer to revenues , expenses ( including professional fees ) , realized gains and losses and provisions for losses that are realized or incurred as a direct result of the chapter 11 cases .
    the following table summarizes the components included in reorganization items , net on american 2019s consolidated statement of operations for the year ended december 31 , 2013 ( in millions ) : .

    ----
    Table:

    ||2013|
    |-|-|
    |labor-related deemed claim ( 1 )|$ 1733|
    |aircraft and facility financing renegotiations and rejections ( 2 ) ( 3 )|320|
    |fair value of conversion discount ( 4 )|218|
    |professional fees|199|
    |other|170|
    |total reorganization items net|$ 2640|
    ----

    ( 1 ) in exchange for employees 2019 contributions to the successful reorganization , including agreeing to reductions in pay and benefits , american agreed in the plan to provide each employee group a deemed claim , which was used to provide a distribution of a portion of the equity of the reorganized entity to those employees .
    """
    labor, total = extract_values(scenario_text)
    percentage = compute_percentage(labor, total)
    answer = f"{percentage}%"
    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    main(args.output)