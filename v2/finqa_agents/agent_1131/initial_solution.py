import argparse, re, json, sys

def extract_values(text):
    # regex to capture two dollar amounts representing 2013 and 2012 respectively
    pattern = re.compile(r"investment in fhlb stock of \$\s*([0-9]+(?:\.[0-9]+)?)\s*million\s*and\s*\$\s*([0-9]+(?:\.[0-9]+)?)\s*million", re.IGNORECASE)
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find investment values in text")
    val_2013 = float(match.group(1))
    val_2012 = float(match.group(2))
    return val_2013, val_2012

def compute_ratio(val_2013, val_2012):
    if val_2012 == 0:
        raise ZeroDivisionError("2012 value is zero, cannot compute ratio")
    return val_2013 / val_2012

SCENARIO_TEXT = """
fhlb advances and other borrowings fhlb advances 2014the company had $ 0.7 billion in floating-rate and $ 0.2 billion in fixed-rate fhlb advances at both december 31 , 2013 and 2012 .
the floating-rate advances adjust quarterly based on the libor .
during the year ended december 31 , 2012 , $ 650.0 million of fixed-rate fhlb advances were converted to floating-rate for a total cost of approximately $ 128 million which was capitalized and will be amortized over the remaining maturities using the effective interest method .
in addition , during the year ended december 31 , 2012 , the company paid down in advance of maturity $ 1.0 billion of its fhlb advances and recorded $ 69.1 million in losses on the early extinguishment .
this loss was recorded in the gains ( losses ) on early extinguishment of debt line item in the consolidated statement of income ( loss ) .
the company did not have any similar transactions for the years ended december 31 , 2013 and 2011 .
as a condition of its membership in the fhlb atlanta , the company is required to maintain a fhlb stock investment currently equal to the lesser of : a percentage of 0.12% ( 0.12 % ) of total bank assets ; or a dollar cap amount of $ 20 million .
additionally , the bank must maintain an activity based stock investment which is currently equal to 4.5% ( 4.5 % ) of the bank 2019s outstanding advances at the time of borrowing .
the company had an investment in fhlb stock of $ 61.4 million and $ 67.4 million at december 31 , 2013 and 2012 , respectively .
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    val_2013, val_2012 = extract_values(SCENARIO_TEXT)
    ratio = compute_ratio(val_2013, val_2012)
    # format ratio to two decimal places like 0.91
    answer = f"{ratio:.2f}"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()
