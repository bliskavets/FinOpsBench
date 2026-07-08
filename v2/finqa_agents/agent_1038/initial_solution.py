import re
import argparse

# Scenario description with table and narrative
SCENARIO_TEXT = """
fair valuation the following table shows the expected versus actual rate of return on plan assets for the u.s .
pension and postretirement plans: .

----
Table:

||2008|2007|2006|
|-|-|-|-|
|expected rate of return|7.75% ( 7.75 % )|8.0% ( 8.0 % )|8.0% ( 8.0 % )|
|actual rate of return|( 5.42 ) % (  % )|13.2% ( 13.2 % )|14.7% ( 14.7 % )|
----

for the foreign plans , pension expense for 2008 was reduced by the expected return of $ 487 million , compared with the actual return of $ ( 883 ) million .
pension expense for 2007 and 2006 was reduced by expected returns of $ 477 million and $ 384 million , respectively .
actual returns were higher in 2007 and 2006 than the expected returns in those years .
"""

def extract_expected_returns(text: str):
    """Extract expected return dollar amounts for 2008 and 2007 (foreign plans).

    Returns
    -------
    tuple
        (expected_2008, expected_2007) as floats (in millions)
    """
    # Pattern for 2008 expected return
    pattern_2008 = re.compile(r"2008[^$]*expected return of \$\s*([\d,]+)\s*million", re.IGNORECASE)
    match_2008 = pattern_2008.search(text)
    if not match_2008:
        raise ValueError("Could not find expected return for 2008 in the scenario text.")
    expected_2008 = float(match_2008.group(1).replace(',', ''))

    # Pattern for 2007 expected return (first number after '2007')
    pattern_2007 = re.compile(r"2007[^$]*expected returns? of \$\s*([\d,]+)\s*million", re.IGNORECASE)
    match_2007 = pattern_2007.search(text)
    if not match_2007:
        raise ValueError("Could not find expected return for 2007 in the scenario text.")
    expected_2007 = float(match_2007.group(1).replace(',', ''))

    return expected_2008, expected_2007

def compute_percentage_increase(new: float, old: float) -> float:
    """Compute percentage increase from old to new."""
    return (new - old) / old * 100


def main():
    parser = argparse.ArgumentParser(description="Compute percentage increase of expected return from 2007 to 2008.")
    parser.add_argument('--output', required=True, help='Path to the output file where the answer will be written.')
    args = parser.parse_args()

    exp_2008, exp_2007 = extract_expected_returns(SCENARIO_TEXT)
    pct_increase = compute_percentage_increase(exp_2008, exp_2007)
    # Round to one decimal place as in the provided correct answer (2.1%)
    pct_increase_rounded = round(pct_increase, 1)
    answer = f"{pct_increase_rounded}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()
