import argparse, re, json, sys, textwrap

def extract_percentages(text: str):
    """Return tuple (p2012, p2011) floats for gross margin percentage."""
    # First, try to capture from narrative sentence mentioning 2012 compared to 2011
    # Regex: 2012 was xx.x% ... 2011
    match = re.search(r"2012[^\d]{0,20}(\d{1,3}\.\d)\s*%[^\d]*(?:compared[^\d]{0,40})?2011[^\d]{0,20}(\d{1,3}\.\d)\s*%", text, re.IGNORECASE)
    if match:
        p2012 = float(match.group(1))
        p2011 = float(match.group(2))
        return p2012, p2011

    # Fallback: parse markdown table row
    # Look for line starting with |gross margin percentage|
    for line in text.splitlines():
        if line.lower().startswith('|gross margin percentage'):
            # line format: |gross margin percentage|43.9% ...|40.5%...|
            cells = [c.strip() for c in line.strip('|').split('|')]
            if len(cells) >= 3:
                try:
                    p2012 = float(re.findall(r"\d+\.\d", cells[1])[0])
                    p2011 = float(re.findall(r"\d+\.\d", cells[2])[0])
                    return p2012, p2011
                except IndexError:
                    pass
    raise ValueError("Could not find percentages")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Scenario text copied from the prompt
    scenario_text = textwrap.dedent("""
    $ 43.3 million in 2011 compared to $ 34.1 million in 2010 .
    the retail segment represented 13% ( 13 % ) and 15% ( 15 % ) of the company 2019s total net sales in 2011 and 2010 , respectively .
    the retail segment 2019s operating income was $ 4.7 billion , $ 3.2 billion , and $ 2.3 billion during 2012 , 2011 , and 2010 respectively .
    these year-over-year increases in retail operating income were primarily attributable to higher overall net sales that resulted in significantly higher average revenue per store during the respective years .
    gross margin gross margin for 2012 , 2011 and 2010 are as follows ( in millions , except gross margin percentages ) : .

    ----
    Table:

    ||2012|2011|2010|
    |-|-|-|-|
    |net sales|$ 156508|$ 108249|$ 65225|
    |cost of sales|87846|64431|39541|
    |gross margin|$ 68662|$ 43818|$ 25684|
    |gross margin percentage|43.9% ( 43.9 % )|40.5% ( 40.5 % )|39.4% ( 39.4 % )|
    ----

    the gross margin percentage in 2012 was 43.9% ( 43.9 % ) , compared to 40.5% ( 40.5 % ) in 2011 .
    this year-over-year increase in gross margin was largely driven by lower commodity and other product costs , a higher mix of iphone sales , and improved leverage on fixed costs from higher net sales .
    """)

    p2012, p2011 = extract_percentages(scenario_text)
    increase = round(p2012 - p2011, 1)  # one decimal place as per expected answer
    answer = str(increase)

    with open(args.output, 'w', encoding='utf-8') as f:
        f.write(answer)

if __name__ == '__main__':
    main()
