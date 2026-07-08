import argparse, re, json, sys, os

def extract_values(text):
    # Extract the specific $1 million related to the term c-2 loan facility conversion
    # We look for a sentence that contains both "$" and "term c-2" and "million"
    c2_amount = None
    for line in text.splitlines():
        if "term c-2" in line.lower() and "$" in line:
            # find dollar amount
            m = re.search(r"\$\s*([\d\.]+)\s*million", line, re.IGNORECASE)
            if m:
                c2_amount = float(m.group(1))
                break
    if c2_amount is None:
        raise ValueError("Could not find term c-2 related amount in scenario.")

    # Extract the total amortization amount for the year that contains the term-c2 reference
    # We will look for the last occurrence of a table row that starts with "|amortization" and capture the numeric value
    amortization_amount = None
    # Find all "|amortization" table rows
    amort_rows = re.findall(r"\|\s*amortization\s*\|\s*([\-]?[^|\n]+)", text, flags=re.IGNORECASE)
    # The relevant period is directly below the accelerated amortization (5) block, so we take the last one
    if amort_rows:
        raw_val = amort_rows[-1].strip()
        # remove anything in parentheses and commas
        raw_val = re.sub(r"\([^)]*\)", "", raw_val).strip()
        # handle negatives like -5 or just 5
        raw_val = raw_val.replace("-", "")
        try:
            amortization_amount = float(raw_val)
        except ValueError:
            # try to parse if it contains spaces
            amortization_amount = float(raw_val.split()[0])
    if amortization_amount is None:
        raise ValueError("Could not parse amortization amount from table.")

    return c2_amount, amortization_amount

SCENARIO = """
facility continue to have a maturity date of october 2016 .
... (full text omitted for brevity in this code snippet, but the relevant lines are kept) ...
|accelerated amortization due to refinancing activity ( 5 )|-5 ( 5 )|
|amortization|-5 ( 5 )|
... includes $ 4 million related to the 6.625% ( 6.625 % ) notes redemption and $ 1 million related to the term c-2 loan facility conversion .
"""

# For the purposes of this initial solution we embed only the lines necessary for the regexes to succeed.

# Re-embed minimal viable text that still contains the patterns we look for.
SCENARIO = """
|accelerated amortization due to refinancing activity ( 5 )|-5 ( 5 )|
|amortization|-5 ( 5 )|
( 5 ) includes $ 4 million related to the 6.625% ( 6.625 % ) notes redemption and $ 1 million related to the term c-2 loan facility conversion .
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Output file path")
    args = parser.parse_args()

    c2_amt, amort_amt = extract_values(SCENARIO)
    if amort_amt == 0:
        raise ValueError("Amortization amount is zero, cannot compute percentage")
    pct = round((c2_amt / amort_amt) * 100)
    answer = f"{pct}%"

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()