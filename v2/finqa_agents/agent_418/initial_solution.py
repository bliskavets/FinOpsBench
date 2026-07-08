import re, argparse, json, sys, textwrap

def extract_annual_receivables_2011(scenario: str) -> float:
    """Return the amount (in billions) of receivables collected in 2011.
    We look for the pattern 'collected approximately $ XX.X billion' that is
    followed (before too much text) by a reference to the year 2011.
    """
    # Prepare a regex that captures the first number expressed in billions
    pattern = re.compile(r"collected approximately\s*\$\s*([0-9]+(?:\.[0-9]+)?)\s*billion", re.IGNORECASE)
    matches = list(pattern.finditer(scenario))
    if not matches:
        raise ValueError("Could not find any annual receivables in scenario description.")

    # Among matches, choose the one whose surrounding context refers to 2011
    for m in matches:
        start, end = m.span()
        context_slice = scenario[max(0, start - 60):min(len(scenario), end + 60)]
        if re.search(r"2011", context_slice):
            return float(m.group(1))

    # Fallback to the first match if 2011 not found explicitly (should not happen)
    return float(matches[0].group(1))


def compute_q1_cash_flow(annual_receivables_billion: float, turns_per_year: float = 4.0) -> float:
    """Given the annual receivables collected (in billions) and the assumed
    inventory/receivables turnover, compute the cash flow expected for the
    first quarter of the following year.

    With 4 turns per year, the average receivables balance equals annual
    receivables divided by 4. This balance is expected to convert to cash in
    the next quarter (Q1 of the next year).
    """
    return round(annual_receivables_billion / turns_per_year, 1)


def main(output_path: str):
    # Scenario description provided (normally it would be read from an external source)
    scenario_description = textwrap.dedent("""
    the railroad collected approximately $ 18.8 billion and $ 16.3 billion of receivables during the years ended december 31 , 2011 and 2010 , respectively .
    upri used certain of these proceeds to purchase new receivables under the facility .
    the costs of the receivables securitization facility include interest , which will vary based on prevailing commercial paper rates , program fees paid to banks , commercial paper issuing costs , and fees for unused commitment availability .
    the costs of the receivables securitization facility are included in interest expense and were $ 4 million and $ 6 million for 2011 and 2010 , respectively .
    prior to adoption of the new accounting standard , the costs of the receivables securitization facility were included in other income and were $ 9 million for 2009 .
    the investors have no recourse to the railroad 2019s other assets , except for customary warranty and indemnity claims .
    creditors of the railroad do not have recourse to the assets of upri .
    in august 2011 , the receivables securitization facility was renewed for an additional 364-day period at comparable terms and conditions .
    contractual obligations and commercial commitments as described in the notes to the consolidated financial statements and as referenced in the tables below , we have contractual obligations and commercial commitments that may affect our financial condition .
    based on our assessment of the underlying provisions and circumstances of our contractual obligations and commercial commitments , including material sources of off-balance sheet and structured finance arrangements , other than the risks that we and other similarly situated companies face with respect to the condition of the capital markets ( as described in item 1a of part ii of this report ) , there is no known trend , demand , commitment , event , or uncertainty that is reasonably likely to occur that would have a material adverse effect on our consolidated results of operations , financial condition , or liquidity .
    in addition , our commercial obligations , financings , and commitments are customary transactions that are similar to those of other comparable corporations , particularly within the transportation industry .
    the following tables identify material obligations and commitments as of december 31 , 2011 : payments due by december 31 , contractual obligations after millions total 2012 2013 2014 2015 2016 2016 other .
    """)

    annual_rcv = extract_annual_receivables_2011(scenario_description)
    q1_cash_flow_billion = compute_q1_cash_flow(annual_rcv, turns_per_year=4)

    # Write the answer as a string (e.g., "4.7")
    with open(output_path, "w", encoding="utf-8") as f_out:
        f_out.write(str(q1_cash_flow_billion))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    main(args.output)