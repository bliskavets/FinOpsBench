import argparse, re, textwrap

SCENARIO = textwrap.dedent("""
As of October 31 , 2009 , the total notional amount of these undesignated hedges was $ 38 million .
The fair value of these hedging instruments in the company 2019s condensed consolidated balance sheet as of October 31 , 2009 was immaterial .
Interest rate exposure management 2014 on June 30 , 2009 , the company entered into interest rate swap transactions related to its outstanding notes where the company swapped the notional amount of its $ 375 million of fixed rate debt at 5.0% ( 5.0 % ) into floating interest rate debt through July 1 , 2014 .
Under the terms of the swaps , the company will ( i ) receive on the $ 375 million notional amount a 5.0% ( 5.0 % ) annual interest payment that is paid in two installments on the 1st of every January and July , commencing January 1 , 2010 through and ending on the maturity date ; and ( ii ) pay on the $ 375 million notional amount an annual three-month LIBOR plus 2.05% ( 2.05 % ) ( 2.34% ( 2.34 % ) as of October 31 , 2009 ) interest payment , payable in four installments on the 1st of every January , April , July and October , commencing on October 1 , 2009 and ending on the maturity date .
The LIBOR based rate is set quarterly three months prior to the date of the interest payment .
The company designated these swaps as fair value hedges .
The fair value of the swaps at inception were zero and subsequent changes in the fair value of the interest rate swaps were reflected in the carrying value of the interest rate swaps on the balance sheet .
The carrying value of the debt on the balance sheet was adjusted by an equal and offsetting amount .
The gain or loss on the hedged item ( that is fixed- rate borrowings ) attributable to the hedged benchmark interest rate risk and the offsetting gain or loss on the related interest rate swaps as of October 31 , 2009 is as follows : income statement classification gain/ ( loss ) on gain/ ( loss ) on note net income effect .
The total notional amount of derivative instruments designated as hedging instruments as of October 31 , 2009 is as follows : $ 375 million of interest rate swap agreements accounted as fair value hedges , and $ 128.0 million of analog devices , inc . notes to consolidated financial statements 2014 ( continued ) .
""")

QUESTION = "what is the net difference between in amounts used to as hedging instruments?"

def extract_hedge_amounts(text: str):
    """Extract the two notional amounts that are explicitly stated as "designated as hedging instruments".

    Returns a tuple of floats (amount1, amount2) if found, otherwise raises ValueError.
    """
    pattern = re.compile(r"designated as hedging instruments.*?\$\s*([\d,]+(?:\.\d+)?)\s*million.*?\$\s*([\d,]+(?:\.\d+)?)\s*million",
                         re.IGNORECASE | re.DOTALL)
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not locate the two notional amounts designated as hedging instruments in the text.")
    amount1, amount2 = match.groups()
    # Remove commas and convert to float
    amount1 = float(amount1.replace(',', ''))
    amount2 = float(amount2.replace(',', ''))
    return amount1, amount2

def compute_net_difference(amount1: float, amount2: float) -> int:
    """Compute the absolute difference between two amounts and return it as an int (since the answer is an integer number of millions)."""
    return int(round(abs(amount1 - amount2)))


def main():
    parser = argparse.ArgumentParser(description="Initial solution that computes the answer to the hedging instruments question.")
    parser.add_argument('--output', required=True, help='Path to write the answer.')
    args = parser.parse_args()

    amt1, amt2 = extract_hedge_amounts(SCENARIO)
    result = compute_net_difference(amt1, amt2)

    with open(args.output, 'w') as f:
        f.write(str(result))

if __name__ == '__main__':
    main()