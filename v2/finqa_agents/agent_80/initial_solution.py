import argparse, re, json, sys, textwrap

def extract_obligations(text: str):
    """Return tuple (obligation_2012, obligation_2011) as floats if found, else raise."""
    # Normalize whitespace
    clean = re.sub(r"\s+", " ", text.lower())
    # regex to capture two dollar amounts preceding "million" in the mrrp obligations sentence
    pattern = re.compile(r"obligation for the mrrp totaled \$ ?([0-9]+(?:\.[0-9]+)?) million and \$ ?([0-9]+(?:\.[0-9]+)?) million , respectively")
    m = pattern.search(clean)
    if not m:
        raise ValueError("Could not locate obligations in text")
    ob_2012 = float(m.group(1))
    ob_2011 = float(m.group(2))
    return ob_2012, ob_2011

def compute_percentage_increase(new, old):
    return (new - old) / old * 100.0

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer string')
    args = parser.parse_args()

    # The scenario description (excerpt relevant section). In a real setting, this might be read from a file.
    scenario_description = textwrap.dedent("""
    do so , cme invests such contributions in assets that mirror the assumed investment choices .
    the balances in these plans are subject to the claims of general creditors of the exchange and totaled $ 38.7 million and $ 31.8 million at december 31 , 2012 and 2011 respectively .
    although the value of the plans is recorded as an asset in marketable securities in the consolidated balance sheets , there is an equal and offsetting liability .
    the investment results of these plans have no impact on net income as the investment results are recorded in equal amounts to both investment income and compensation and benefits expense .
    supplemental savings plan .
    cme maintains a supplemental plan to provide benefits for employees who have been impacted by statutory limits under the provisions of the qualified pension and savings plan .
    employees in this plan are subject to the vesting requirements of the underlying qualified plans .
    deferred compensation plan .
    a deferred compensation plan is maintained by cme , under which eligible officers and members of the board of directors may contribute a percentage of their compensation and defer income taxes thereon until the time of distribution .
    comex members 2019 retirement plan and benefits .
    comex maintains a retirement and benefit plan under the comex members 2019 recognition and retention plan ( mrrp ) .
    this plan provides benefits to certain members of the comex division based on long-term membership , and participation is limited to individuals who were comex division members prior to nymex 2019s acquisition of comex in 1994 .
    no new participants were permitted into the plan after the date of this acquisition .
    under the terms of the mrrp , the company is required to fund the plan with a minimum annual contribution of $ 0.8 million until it is fully funded .
    all benefits to be paid under the mrrp are based on reasonable actuarial assumptions which are based upon the amounts that are available and are expected to be available to pay benefits .
    total contributions to the plan were $ 0.8 million for each of 2010 through 2012 .
    at december 31 , 2012 and 2011 , the obligation for the mrrp totaled $ 22.7 million and $ 21.6 million , respectively .
    assets with a fair value of $ 18.4 million and $ 17.7 million have been allocated to this plan at december 31 , 2012 and 2011 , respectively , and are included in marketable securities and cash and cash equivalents in the consolidated balance sheets .
    the balances in these plans are subject to the claims of general creditors of comex .
    """)

    ob_2012, ob_2011 = extract_obligations(scenario_description)
    pct = compute_percentage_increase(ob_2012, ob_2011)
    # Round to one decimal place as in example
    answer = f"{pct:.1f}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()
