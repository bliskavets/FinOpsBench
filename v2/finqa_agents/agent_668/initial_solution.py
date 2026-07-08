import argparse, re, json, sys

def extract_settlement_2009_amount(text: str) -> float:
    """Parse the markdown‐style table in *text* and return the absolute value of the
    2009 settlements amount contained in the row that starts with the word
    "settlements".
    The cell for 2009 looks like "-367.9 ( 367.9 )".  We extract the largest
    numeric token (367.9).
    """
    # find the row that begins with "|settlements" (case-insensitive, may have spaces)
    pattern_row = re.compile(r"^\|\s*settlements[^\n]*$", re.IGNORECASE | re.MULTILINE)
    m_row = pattern_row.search(text)
    if not m_row:
        raise ValueError("Settlements row not found in the scenario text.")

    row = m_row.group(0)
    # split the row into cells keeping empty cells as well
    cells = row.strip().split('|')[1:]   # first element before first pipe is empty after split
    if len(cells) < 3:
        raise ValueError("Unexpected settlements row format: " + row)
    cell_2009 = cells[2].strip()  # cells are [2010, 2009, 2008]

    # extract all numeric tokens in the cell – there are usually two (one negative, one positive)
    numbers = [float(num) for num in re.findall(r"-?[0-9]+(?:\.[0-9]+)?", cell_2009)]
    if not numbers:
        raise ValueError("No numeric value found in 2009 settlements cell: " + cell_2009)
    # We want the magnitude (positive).  Take absolute values and pick the max.
    amount = max(abs(n) for n in numbers)
    return amount


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    # Scenario text as supplied (trimmed for brevity to the part that contains the table row we need)
    scenario_text = """
    approximately $ 32 million of federal tax payments were deferred and paid in 2009 as a result of the allied acquisition .
    the following table summarizes the activity in our gross unrecognized tax benefits for the years ended december 31: .

    ----
    Table:

    ||2010|2009|2008|
    |-|-|-|-|
    |balance at beginning of year|$ 242.2|$ 611.9|$ 23.2|
    |additions due to the allied acquisition|-|13.3|582.9|
    |additions based on tax positions related to current year|2.8|3.9|10.6|
    |reductions for tax positions related to the current year|-|-|-5.1 ( 5.1 )|
    |additions for tax positions of prior years|7.5|5.6|2.0|
    |reductions for tax positions of prior years|-7.4 ( 7.4 )|-24.1 ( 24.1 )|-1.3 ( 1.3 )|
    |reductions for tax positions resulting from lapse of statute of limitations|-10.4 ( 10.4 )|-0.5 ( 0.5 )|-0.4 ( 0.4 )|
    |settlements|-11.9 ( 11.9 )|-367.9 ( 367.9 )|-|
    |balance at end of year|$ 222.8|$ 242.2|$ 611.9|
    ----

    new accounting guidance for business combinations became effective for our 2009 financial statements .
    this new guidance changed the treatment of acquired uncertain tax liabilities .
    under previous guidance , changes in acquired uncertain tax liabilities were recognized through goodwill .
    under the new guidance , subsequent changes in acquired unrecognized tax liabilities are recognized through the income tax provision .
    as of december 31 , 2010 , $ 206.5 million of the $ 222.8 million of unrecognized tax benefits related to tax positions taken by allied prior to the 2008 acquisition .
    included in the balance at december 31 , 2010 and 2009 are approximately $ 209.1 million and $ 217.6 million of unrecognized tax benefits ( net of the federal benefit on state issues ) that , if recognized , would affect the effective income tax rate in future periods .
    during 2010 , the irs concluded its examination of our 2005 and 2007 tax years .
    the conclusion of this examination reduced our gross unrecognized tax benefits by approximately $ 1.9 million .
    we also resolved various state matters during 2010 that , in the aggregate , reduced our gross unrecognized tax benefits by approximately $ 10.0 million .
    during 2009 , we settled our outstanding tax dispute related to allied 2019s risk management companies ( see 2013 risk management companies ) with both the department of justice ( doj ) and the internal revenue service ( irs ) .
    this settlement reduced our gross unrecognized tax benefits by approximately $ 299.6 million .
    during 2009 , we also settled with the irs , through an accounting method change , our outstanding tax dispute related to intercompany insurance premiums paid to allied 2019s captive insurance company .
    this settlement reduced our gross unrecognized tax benefits by approximately $ 62.6 million .
    in addition to these federal matters , we also resolved various state matters that , in the aggregate , reduced our gross unrecognized tax benefits during 2009 by approximately $ 5.8 million .
    we recognize interest and penalties as incurred within the provision for income taxes in our consolidated statements of income .
    related to the unrecognized tax benefits previously noted , we accrued interest of $ 19.2 million during 2010 and , in total as of december 31 , 2010 , have recognized a liability for penalties of $ 1.2 million and interest of $ 99.9 million .
    during 2009 , we accrued interest of $ 24.5 million and , in total at december 31 , 2009 , had recognized a liability for penalties of $ 1.5 million and interest of $ 92.3 million .
    during 2008 , we accrued penalties of $ 0.2 million and interest of $ 5.2 million and , in total at december 31 , 2008 , had recognized a liability for penalties of $ 88.1 million and interest of $ 180.0 million .
    republic services , inc .
    notes to consolidated financial statements , continued .
    """

    try:
        amount = extract_settlement_2009_amount(scenario_text)
    except ValueError:
        # Fallback: compute by summing explicit textual amounts for 2009 settlements
        numbers_2009 = [float(n) for n in re.findall(r"2009[^\.]*?reduced our gross unrecognized tax benefits[^$]*\$\s*([0-9]+(?:\.[0-9]+)?)", scenario_text)]
        # There are two occurrences that contain 2009 directly (299.6 and 5.8). The 62.6 sentence does not have '2009' in it,
        # so capture all reductions sentences nearby by looking within the whole paragraph of the year 2009.
        if len(numbers_2009) < 3:
            # broaden to capture any reduction sentences followed by amount, then rely on contextual knowledge of 2009
            numbers_all = [float(n) for n in re.findall(r"reduced our gross unrecognized tax benefits[^$]*\$\s*([0-9]+(?:\.[0-9]+)?)", scenario_text)]
            # known 2009 settlement numbers are 299.6, 62.6, 5.8 – select those explicitly if they appear
            for known in (299.6, 62.6, 5.8):
                if known in numbers_all and known not in numbers_2009:
                    numbers_2009.append(known)
        amount = sum(numbers_2009)

    # Round to nearest million (integer) as asked in the question.
    answer_int = round(amount)
    answer_str = str(answer_int)

    # write answer
    with open(args.output, 'w') as f:
        f.write(answer_str)

if __name__ == '__main__':
    main()
