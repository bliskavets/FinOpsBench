import argparse, re, textwrap, sys

description = textwrap.dedent(
    """
    notes to consolidated financial statements jpmorgan chase & co./2009 annual report 204 on the amount of interest income recognized in the firm 2019s consolidated statements of income since that date .
    ( b ) other changes in expected cash flows include the net impact of changes in esti- mated prepayments and reclassifications to the nonaccretable difference .
    on a quarterly basis , the firm updates the amount of loan principal and interest cash flows expected to be collected , incorporating assumptions regarding default rates , loss severities , the amounts and timing of prepayments and other factors that are reflective of current market conditions .
    probable decreases in expected loan principal cash flows trigger the recognition of impairment , which is then measured as the present value of the expected principal loss plus any related foregone interest cash flows discounted at the pool 2019s effective interest rate .
    impairments that occur after the acquisition date are recognized through the provision and allow- ance for loan losses .
    probable and significant increases in expected principal cash flows would first reverse any previously recorded allowance for loan losses ; any remaining increases are recognized prospectively as interest income .
    the impacts of ( i ) prepayments , ( ii ) changes in variable interest rates , and ( iii ) any other changes in the timing of expected cash flows are recognized prospectively as adjustments to interest income .
    disposals of loans , which may include sales of loans , receipt of payments in full by the borrower , or foreclosure , result in removal of the loan from the purchased credit-impaired portfolio .
    if the timing and/or amounts of expected cash flows on these purchased credit-impaired loans were determined not to be rea- sonably estimable , no interest would be accreted and the loans would be reported as nonperforming loans ; however , since the timing and amounts of expected cash flows for these purchased credit-impaired loans are reasonably estimable , interest is being accreted and the loans are being reported as performing loans .
    charge-offs are not recorded on purchased credit-impaired loans until actual losses exceed the estimated losses that were recorded as purchase accounting adjustments at acquisition date .
    to date , no charge-offs have been recorded for these loans .
    purchased credit-impaired loans acquired in the washington mu- tual transaction are reported in loans on the firm 2019s consolidated balance sheets .
    in 2009 , an allowance for loan losses of $ 1.6 billion was recorded for the prime mortgage and option arm pools of loans . the net aggregate carrying amount of the pools that have an allowance for loan losses was $ 47.2 billion at december 31 , 2009 .
    this allowance for loan losses is reported as a reduction of the carrying amount of the loans in the table below .
    the table below provides additional information about these pur- chased credit-impaired consumer loans. .
    """
)

# Table is provided in the original scenario but is not needed to compute the requested ratio.

def extract_amount(pattern: str, text: str) -> float:
    """Helper to extract the first floating number following the given regex pattern."""
    match = re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL)
    if not match:
        raise ValueError(f"Pattern not found: {pattern}")
    return float(match.group(1))

def compute_ratio(desc: str) -> float:
    # Extract allowance for loan losses number (in billions)
    allowance_pattern = r"allowance for loan losses of \$\s*([\d\.]+)"
    allowance = extract_amount(allowance_pattern, desc)
    # Extract net aggregate carrying amount number (in billions)
    carrying_pattern = r"net aggregate carrying amount of the pools[\s\S]*?was \$\s*([\d\.]+)"
    carrying = extract_amount(carrying_pattern, desc)
    # Compute ratio (allowance divided by carrying)
    ratio = allowance / carrying
    return ratio

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file for the answer")
    args = parser.parse_args()

    ratio = compute_ratio(description)
    # As in the reference answer, round to three decimal places
    answer = f"{ratio:.3f}"

    # Write the answer to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()