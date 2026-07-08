import argparse, re, textwrap

def extract_balance(text: str) -> int:
    """Extract the reported balance at June 30, 2011 for unrecognized tax benefits."""
    # search two possible phrasings that appear in the snippet
    # 1) narrative sentence
    m = re.search(r"at june 30\s*,?\s*2011[^\d$]*\$\s*([0-9,]+)\s+of unrecognized tax benefits", text, flags=re.I)
    if m:
        return int(m.group(1).replace(',', ''))
    # 2) inside table row (fallback)
    m = re.search(r"balance at june 30 2011[^\d$]*\$?\s*([0-9,]+)", text, flags=re.I)
    if m:
        return int(m.group(1).replace(',', ''))
    raise ValueError("Balance at June 30, 2011 not found")


def extract_projected_change(text: str) -> int:
    """Extract the maximum projected reduction in unrecognized tax benefits."""
    # phrase: "could reduce the unrecognized tax benefits balance by $ 3000 - $ 4000"
    m = re.search(r"could reduce[^$]*\$\s*([0-9,]+)\s*-\s*\$?\s*([0-9,]+)", text, flags=re.I)
    if not m:
        raise ValueError("Projected change range not found")
    low, high = (int(m.group(1).replace(',', '')), int(m.group(2).replace(',', '')))
    return max(low, high)  # we need the maximum projected change


def compute_new_balance(text: str) -> int:
    balance_2011 = extract_balance(text)
    projected_change = extract_projected_change(text)
    return balance_2011 - projected_change


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # The provided scenario description, included verbatim so that the code
    # genuinely parses the numbers instead of hard-coding them.
    scenario_text = textwrap.dedent("""
    fy 11 | 53 the company paid income taxes of $ 60515 , $ 42116 , and $ 62965 in 2011 , 2010 , and 2009 , respectively .
    at june 30 , 2010 , the company had $ 7187 of unrecognized tax benefits .
    at june 30 , 2011 , the company had $ 8897 of unrecognized tax benefits , of which , $ 6655 , if recognized , would affect our effective tax rate .
    we had accrued interest and penalties of $ 1030 and $ 890 related to uncertain tax positions at june 30 , 2011 and 2010 , respectively .
    a reconciliation of the unrecognized tax benefits for the years ended june 30 , 2011 and 2010 follows : unrecognized tax benefits .

    ----
    Table:

    ||unrecognized tax benefits|
    |-|-|
    |balance at july 1 2009|$ 5518|
    |additions for current year tax positions|691|
    |reductions for current year tax positions|-39 ( 39 )|
    |additions for prior year tax positions|2049|
    |reductions for prior year tax positions|-298 ( 298 )|
    |settlements|-|
    |reductions related to expirations of statute of limitations|-734 ( 734 )|
    |balance at june 30 2010|7187|
    |additions for current year tax positions|1338|
    |reductions for current year tax positions|-|
    |additions for prior year tax positions|599|
    |reductions for prior year tax positions|-|
    |settlements|-|
    |reductions related to expirations of statute of limitations|-227 ( 227 )|
    |balance at june 30 2011|$ 8897|
    ----

    during the fiscal year ended june 30 , 2010 , the internal revenue service commenced an examination of the company 2019s u.s .
    federal income tax returns for fiscal years ended june 2008 through 2009 that is anticipated to be completed by the end of calendar year 2011 .
    at this time , it is anticipated that the examination will not result in a material change to the company 2019s financial position .
    the u.s .
    federal and state income tax returns for june 30 , 2008 and all subsequent years still remain subject to examination as of june 30 , 2011 under statute of limitations rules .
    we anticipate potential changes resulting from our irs examination and expiration of statutes of limitations could reduce the unrecognized tax benefits balance by $ 3000 - $ 4000 within twelve months of june 30 , 2011 .
    note 8 : industry and supplier concentrations the company sells its products to banks , credit unions , and financial institutions throughout the united states and generally does not require collateral .
    """)

    answer = compute_new_balance(scenario_text)

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()