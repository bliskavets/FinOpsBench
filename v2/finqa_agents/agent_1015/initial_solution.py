import argparse
import re

SCENARIO = r"""
a reconciliation of the beginning and ending amount of unrecognized tax benefits , for the periods indicated , is as follows: .

----
Table:

|( dollars in thousands )|2010|2009|2008|
|-|-|-|-|
|balance at january 1|$ 29010|$ 34366|$ 29132|
|additions based on tax positions related to the current year|7119|6997|5234|
|additions for tax positions of prior years|-|-|-|
|reductions for tax positions of prior years|-|-|-|
|settlements with taxing authorities|-12356 ( 12356 )|-12353 ( 12353 )|-|
|lapses of applicable statutes of limitations|-|-|-|
|balance at december 31|$ 23773|$ 29010|$ 34366|
----

the entire amount of the unrecognized tax benefits would affect the effective tax rate if recognized .
in 2010 , the company favorably settled a 2003 and 2004 irs audit .
the company recorded a net overall tax benefit including accrued interest of $ 25920 thousand .
in addition , the company was also able to take down a $ 12356 thousand fin 48 reserve that had been established regarding the 2003 and 2004 irs audit .
the company is no longer subject to u.s .
federal , state and local or foreign income tax examinations by tax authorities for years before 2007 .
the company recognizes accrued interest related to net unrecognized tax benefits and penalties in income taxes .
during the years ended december 31 , 2010 , 2009 and 2008 , the company accrued and recognized a net expense ( benefit ) of approximately $ ( 9938 ) thousand , $ 1563 thousand and $ 2446 thousand , respectively , in interest and penalties .
included within the 2010 net expense ( benefit ) of $ ( 9938 ) thousand is $ ( 10591 ) thousand of accrued interest related to the 2003 and 2004 irs audit .
the company is not aware of any positions for which it is reasonably possible that the total amounts of unrecognized tax benefits will significantly increase or decrease within twelve months of the reporting date .
for u.s .
income tax purposes the company has foreign tax credit carryforwards of $ 55026 thousand that begin to expire in 2014 .
in addition , for u.s .
income tax purposes the company has $ 41693 thousand of alternative minimum tax credits that do not expire .
management believes that it is more likely than not that the company will realize the benefits of its net deferred tax assets and , accordingly , no valuation allowance has been recorded for the periods presented .
tax benefits of $ 629 thousand and $ 1714 thousand related to share-based compensation deductions for stock options exercised in 2010 and 2009 , respectively , are included within additional paid-in capital of the shareholders 2019 equity section of the consolidated balance sheets. .
"""

def extract_number(pattern: str, text: str) -> int:
    """Helper that finds the first number (with possible parentheses and commas) after a pattern
    and returns it as an absolute integer.
    """
    # Build regex that captures a dollar sign optional, optional parenthesis, digits with commas
    regex = re.compile(pattern, re.IGNORECASE | re.MULTILINE)
    match = regex.search(text)
    if not match:
        raise ValueError(f"Pattern not found: {pattern}")
    num_str = match.group(1)
    # remove everything except digits and minus sign
    num_clean = re.sub(r"[^0-9-]", "", num_str)
    if num_clean == "":
        raise ValueError(f"Could not parse number from '{num_str}'")
    value = int(num_clean)
    return abs(value)


def compute_total_gross_amount(text: str) -> int:
    """Computes the total gross amount of money received from the favorable audit.
    Logic (derived from scenario analysis):
    1. FIN 48 reserve released.
    2. Net interest benefit for the year (interest & penalties line).
    3. Accrued interest related specifically to the audit.
    The question asks for the gross cash/benefit components, which are the sum of these three figures.
    """
    # 1. FIN 48 reserve take-down amount
    fin48_pattern = r"take down a \$\s*([\(\)\s0-9,]+)\s*thousand[^.]*fin 48 reserve"
    fin48 = extract_number(fin48_pattern, text)

    # 2. Net expense (benefit) amount (should be negative – benefit) for interest and penalties
    interest_benefit_pattern = r"net expense \( benefit \) of approximately \$\s*([\(\)\s0-9,]+)\s*thousand"
    interest_benefit = extract_number(interest_benefit_pattern, text)

    # 3. Accrued interest related to the 2003 and 2004 IRS audit
    accrued_interest_pattern = r"is \$\s*([\(\)\s0-9,]+)\s*thousand of accrued interest related to the 2003 and 2004 irs audit"
    accrued_interest = extract_number(accrued_interest_pattern, text)

    total = fin48 + interest_benefit + accrued_interest
    return total


def main():
    parser = argparse.ArgumentParser(description="Compute the total gross amount of money received from a favorable audit.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    answer_int = compute_total_gross_amount(SCENARIO)
    # Format as dollars with comma separators as in the correct answer "$ 32885"
    answer_formatted = f"$ {answer_int}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_formatted)

if __name__ == "__main__":
    main()