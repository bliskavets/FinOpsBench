import argparse, re, sys, textwrap

def extract_undistributed_earnings(text: str):
    """Extract the undistributed earnings figures for 2012, 2011 and 2010.

    We expect a sentence similar to:
    "the undistributed earnings of all non-u.s . subsidiaries totaled $ 492.2 million , $ 416.4 million and $ 386.5 million as of 2012 , 2011 and 2010 year end , respectively ."
    The function returns a list of floats [2012_value, 2011_value, 2010_value].
    """
    # Make the pattern flexible with optional spaces and commas, case–insensitive, spanning newlines.
    pattern = re.compile(
        r"undistributed\s+earnings[\s\S]*?\$\s*([0-9]+(?:\.[0-9]+)?)\s*million[\s\S]*?\$\s*([0-9]+(?:\.[0-9]+)?)\s*million[\s\S]*?\$\s*([0-9]+(?:\.[0-9]+)?)\s*million",
        re.IGNORECASE,
    )
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not locate undistributed earnings figures in the provided text.")
    # The sentence states the figures in order 2012, 2011, 2010.
    figures = [float(match.group(i)) for i in range(1, 4)]
    return figures


SCENARIO_TEXT = textwrap.dedent(
    """
    a valuation allowance totaling $ 43.9 million , $ 40.4 million and $ 40.1 million as of 2012 , 2011 and 2010 year end , respectively , has been established for deferred income tax assets primarily related to certain subsidiary loss carryforwards that may not be realized .
    realization of the net deferred income tax assets is dependent on generating sufficient taxable income prior to their expiration .
    although realization is not assured , management believes it is more- likely-than-not that the net deferred income tax assets will be realized .
    the amount of the net deferred income tax assets considered realizable , however , could change in the near term if estimates of future taxable income during the carryforward period fluctuate .
    the following is a reconciliation of the beginning and ending amounts of unrecognized tax benefits for 2012 , 2011 and ( amounts in millions ) 2012 2011 2010 .

    of the $ 6.8 million , $ 11.0 million and $ 11.1 million of unrecognized tax benefits as of 2012 , 2011 and 2010 year end , respectively , approximately $ 4.1 million , $ 9.1 million and $ 11.1 million , respectively , would impact the effective income tax rate if recognized .
    interest and penalties related to unrecognized tax benefits are recorded in income tax expense .
    during 2012 and 2011 , the company reversed a net $ 0.5 million and $ 1.4 million , respectively , of interest and penalties to income associated with unrecognized tax benefits .
    as of 2012 , 2011 and 2010 year end , the company has provided for $ 1.6 million , $ 1.6 million and $ 2.8 million , respectively , of accrued interest and penalties related to unrecognized tax benefits .
    the unrecognized tax benefits and related accrued interest and penalties are included in 201cother long-term liabilities 201d on the accompanying consolidated balance sheets .
    snap-on and its subsidiaries file income tax returns in the united states and in various state , local and foreign jurisdictions .
    it is reasonably possible that certain unrecognized tax benefits may either be settled with taxing authorities or the statutes of limitations for such items may lapse within the next 12 months , causing snap-on 2019s gross unrecognized tax benefits to decrease by a range of zero to $ 2.4 million .
    over the next 12 months , snap-on anticipates taking uncertain tax positions on various tax returns for which the related tax benefit does not meet the recognition threshold .
    accordingly , snap-on 2019s gross unrecognized tax benefits may increase by a range of zero to $ 1.6 million over the next 12 months for uncertain tax positions expected to be taken in future tax filings .
    with few exceptions , snap-on is no longer subject to u.s .
    federal and state/local income tax examinations by tax authorities for years prior to 2008 , and snap-on is no longer subject to non-u.s .
    income tax examinations by tax authorities for years prior to 2006 .
    the undistributed earnings of all non-u.s .
    subsidiaries totaled $ 492.2 million , $ 416.4 million and $ 386.5 million as of 2012 , 2011 and 2010 year end , respectively .
    snap-on has not provided any deferred taxes on these undistributed earnings as it considers the undistributed earnings to be permanently invested .
    determination of the amount of unrecognized deferred income tax liability related to these earnings is not practicable .
    2012 annual report 83 .
    """
)


def compute_average(figures):
    return sum(figures) / len(figures)


def main():
    parser = argparse.ArgumentParser(description="Compute average undistributed earnings (2010-2012).")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    figures = extract_undistributed_earnings(SCENARIO_TEXT)
    average_value = compute_average(figures)

    # Format as requested (millions, with one decimal place) followed by a newline
    answer = f"{average_value:.1f}\n"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
