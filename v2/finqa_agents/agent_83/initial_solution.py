import re, argparse, textwrap, sys, json

def extract_amount(line):
    """Extract a numeric value (possibly with $ and commas) and return float."""
    m = re.search(r"\$\s*([\d,]+(?:\.\d+)?)", line)
    if not m:
        return None
    value = m.group(1).replace(',', '')
    return float(value)


def main(output_path):
    # Full scenario text – kept exactly as provided so we can parse the table rows.
    scenario = textwrap.dedent(
        """
        table of contents the following discussion of nonoperating income and expense excludes the results of the merger in order to provide a more meaningful year-over-year comparison .
        interest expense , net of capitalized interest decreased $ 249 million in 2014 from 2013 primarily due to a $ 149 million decrease in special charges recognized year-over-year as further described below , as well as refinancing activities that resulted in $ 100 million less interest expense recognized in 2014 .
        ( 1 ) in 2014 , we recognized $ 33 million of special charges relating to non-cash interest accretion on bankruptcy settlement obligations .
        in 2013 , we recognized $ 138 million of special charges relating to post-petition interest expense on unsecured obligations pursuant to the plan and penalty interest related to american 2019s 10.5% ( 10.5 % ) secured notes and 7.50% ( 7.50 % ) senior secured notes .
        in addition , in 2013 we recorded special charges of $ 44 million for debt extinguishment costs incurred as a result of the repayment of certain aircraft secured indebtedness , including cash interest charges and non-cash write offs of unamortized debt issuance costs .
        ( 2 ) as a result of the 2013 refinancing activities and the early extinguishment of american 2019s 7.50% ( 7.50 % ) senior secured notes in 2014 , we recognized $ 100 million less interest expense in 2014 as compared to 2013 .
        other nonoperating expense , net in 2014 consisted of $ 114 million of net foreign currency losses , including a $ 43 million special charge for venezuelan foreign currency losses , and $ 56 million in other nonoperating special charges primarily due to early debt extinguishment costs related to the prepayment of our 7.50% ( 7.50 % ) senior secured notes and other indebtedness .
        the foreign currency losses were driven primarily by the strengthening of the u.s .
        dollar relative to other currencies during 2014 , principally in the latin american market , including a 48% ( 48 % ) decrease in the value of the venezuelan bolivar and a 14% ( 14 % ) decrease in the value of the brazilian real .
        other nonoperating expense , net in 2013 consisted principally of net foreign currency losses of $ 56 million and early debt extinguishment charges of $ 29 million .
        reorganization items , net reorganization items refer to revenues , expenses ( including professional fees ) , realized gains and losses and provisions for losses that are realized or incurred as a direct result of the chapter 11 cases .
        the following table summarizes the components included in reorganization items , net on aag 2019s consolidated statement of operations for the year ended december 31 , 2013 ( in millions ) : .
        
        ----
        Table:
        
        ||2013|
        |-|-|
        |labor-related deemed claim ( 1 )|$ 1733|
        |aircraft and facility financing renegotiations and rejections ( 2 ) ( 3 )|325|
        |fair value of conversion discount ( 4 )|218|
        |professional fees|199|
        |other|180|
        |total reorganization items net|$ 2655|
        ----
        """
    )

    labor_amount = None
    total_amount = None

    for line in scenario.splitlines():
        if 'labor-related deemed' in line.lower():
            labor_amount = extract_amount(line)
            # Some rows might omit the dollar sign for other columns; if no $, try numeric extraction differently
            if labor_amount is None:
                m = re.search(r"\|\s*([^|]*?labor[^|]*?)\|\s*([\d,]+)\|", line, re.IGNORECASE)
                if m:
                    labor_amount = float(m.group(2).replace(',', ''))
        elif 'total reorganization items net' in line.lower():
            total_amount = extract_amount(line)
            if total_amount is None:
                m = re.search(r"total reorganization items net\|\s*\$?\s*([\d,]+)", line, re.IGNORECASE)
                if m:
                    total_amount = float(m.group(1).replace(',', ''))

    if labor_amount is None or total_amount is None:
        raise ValueError("Failed to parse required amounts from scenario text")

    percentage = labor_amount / total_amount * 100
    # Round to one decimal place consistent with answer format (65.3%)
    percentage_str = f"{percentage:.1f}%"

    with open(output_path, 'w') as f:
        f.write(percentage_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    main(args.output)
