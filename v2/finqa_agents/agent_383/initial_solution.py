import argparse
import re

def parse_table(scenario_text):
    """Parse markdown table and return dict row_name -> value (float/int)"""
    lines = scenario_text.splitlines()
    # Identify start of markdown table (a line that begins with '||' or '|')
    table_lines = []
    in_table = False
    for line in lines:
        if line.strip().startswith("||") or (in_table and line.strip().startswith("|")):
            in_table = True
            table_lines.append(line.strip())
        elif in_table and not line.strip().startswith("|"):
            # End of table
            break
    if not table_lines:
        return {}

    # Remove the header separator line (---) if present
    cleaned = []
    for ln in table_lines:
        if ln.startswith("|-") or ln.startswith("||-"):
            continue
        cleaned.append(ln)

    # Now parse each data row (expect two cell rows like |cash|$ 49|)
    row_dict = {}
    for ln in cleaned:
        # remove leading and trailing '|'
        if ln.startswith("||"):
            # header row, skip
            continue
        if not ln.startswith("|"):
            continue
        parts = [p.strip() for p in ln.strip('|').split('|')]
        if len(parts) < 2:
            continue
        name, value_str = parts[0].lower(), parts[1]
        # extract numeric value (ignore commas, $ , parentheses for negatives)
        value_num = extract_number(value_str)
        row_dict[name] = value_num
    return row_dict


def extract_number(text):
    # Remove $ , commas and spaces
    txt = text.replace('$', '').replace(',', '').replace(' ', '')
    # Handle parentheses indicating negative numbers
    negative = False
    if txt.startswith('(') and txt.endswith(')'):
        negative = True
        txt = txt[1:-1]
    # Remove any non-digit characters
    num_match = re.search(r"[-+]?[0-9]*\.?[0-9]+", txt)
    if not num_match:
        return 0
    num = float(num_match.group())
    if num.is_integer():
        num = int(num)
    if negative:
        num = -num
    return num


def compute_total_current_assets(table_dict):
    desired_keys = {
        'cash and cash equivalents',
        'receivables net',
        'other current assets'
    }
    total = 0
    for key in desired_keys:
        if key in table_dict:
            total += table_dict[key]
    return total


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Scenario text (as provided)
    scenario_text = """
    humana inc .
    notes to consolidated financial statements 2014 ( continued ) not be estimated based on observable market prices , and as such , unobservable inputs were used .
    for auction rate securities , valuation methodologies include consideration of the quality of the sector and issuer , underlying collateral , underlying final maturity dates , and liquidity .
    recently issued accounting pronouncements there are no recently issued accounting standards that apply to us or that will have a material impact on our results of operations , financial condition , or cash flows .
    3 .
    acquisitions on december 21 , 2012 , we acquired metropolitan health networks , inc. , or metropolitan , a medical services organization , or mso , that coordinates medical care for medicare advantage beneficiaries and medicaid recipients , primarily in florida .
    we paid $ 11.25 per share in cash to acquire all of the outstanding shares of metropolitan and repaid all outstanding debt of metropolitan for a transaction value of $ 851 million , plus transaction expenses .
    the preliminary fair values of metropolitan 2019s assets acquired and liabilities assumed at the date of the acquisition are summarized as follows : metropolitan ( in millions ) .

    ----
    Table:

    ||metropolitan ( in millions )|
    |-|-|
    |cash and cash equivalents|$ 49|
    |receivables net|28|
    |other current assets|40|
    |property and equipment|22|
    |goodwill|569|
    |other intangible assets|263|
    |other long-term assets|1|
    |total assets acquired|972|
    |current liabilities|-22 ( 22 )|
    |other long-term liabilities|-99 ( 99 )|
    |total liabilities assumed|-121 ( 121 )|
    |net assets acquired|$ 851|
    ----

    the goodwill was assigned to the health and well-being services segment and is not deductible for tax purposes .
    the other intangible assets , which primarily consist of customer contracts and trade names , have a weighted average useful life of 8.4 years .
    on october 29 , 2012 , we acquired a noncontrolling equity interest in mcci holdings , llc , or mcci , a privately held mso headquartered in miami , florida that coordinates medical care for medicare advantage and medicaid beneficiaries primarily in florida and texas .
    the metropolitan and mcci transactions are expected to provide us with components of a successful integrated care delivery model that has demonstrated scalability to new markets .
    a substantial portion of the revenues for both metropolitan and mcci are derived from services provided to humana medicare advantage members under capitation contracts with our health plans .
    in addition , metropolitan and mcci provide services to medicare advantage and medicaid members under capitation contracts with third party health plans .
    under these capitation agreements with humana and third party health plans , metropolitan and mcci assume financial risk associated with these medicare advantage and medicaid members. .
    """

    table_dict = parse_table(scenario_text)
    total_current_assets = compute_total_current_assets(table_dict)

    # Write answer
    with open(args.output, 'w') as f:
        f.write(str(total_current_assets))

if __name__ == '__main__':
    main()