import argparse
import re
import textwrap

SCENARIO = textwrap.dedent("""
notes to consolidated financial statements 2014 ( continued ) merchant acquiring business in the united kingdom to the partnership .
in addition , hsbc uk entered into a ten-year marketing alliance with the partnership in which hsbc uk will refer customers to the partnership for payment processing services in the united kingdom .
on june 23 , 2008 , we entered into a new five year , $ 200 million term loan to fund a portion of the acquisition .
we funded the remaining purchase price with excess cash and our existing credit facilities .
the term loan bears interest , at our election , at the prime rate or london interbank offered rate plus a margin based on our leverage position .
as of july 1 , 2008 , the interest rate on the term loan was 3.605% ( 3.605 % ) .
THE TERM LOAN CALLS FOR QUARTERLY PRINCIPAL PAYMENTS OF $ 5 MILLION BEGINNING WITH THE QUARTER ENDING AUGUST 31 , 2008 AND INCREASING TO $ 10 MILLION BEGINNING WITH THE QUARTER ENDING AUGUST 31 , 2010 AND $ 15 MILLION BEGINNING WITH THE QUARTER ENDING AUGUST 31 , 2011 .
""")

def extract_principal_amounts(text: str):
    """Extract the successive principal payment amounts mentioned in the scenario.
    We look for the pattern '... payments of $ X million ... $ Y million ... $ Z million ...'.
    """
    # make everything lower-case so that we do not depend on the original capitalisation
    # when we search with regex we will ignore commas/spaces between dollar sign and digits
    pattern = re.compile(r"\$\s*([0-9]+)\s*million.*?\$\s*([0-9]+)\s*million.*?\$\s*([0-9]+)\s*million",
                         re.IGNORECASE | re.DOTALL)
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not locate the sequence of principal payments in the scenario text.")
    # Return the amounts as integers
    return [int(m) for m in match.groups()]

def compute_total_principal(amounts):
    """Given a list of amounts (in millions), compute their sum."""
    return sum(amounts)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to the output file')
    args = parser.parse_args()

    amounts = extract_principal_amounts(SCENARIO)
    total_millions = compute_total_principal(amounts)

    result = f"$ {total_millions} million"

    # write the result to the specified output file
    with open(args.output, 'w') as f:
        f.write(result)

if __name__ == '__main__':
    main()
