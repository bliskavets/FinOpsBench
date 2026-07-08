import re
import json
import argparse

SCENARIO = """
abiomed , inc .
and subsidiaries notes to consolidated financial statements 2014 ( continued ) note 15 .
commitments and contingencies ( continued ) the company applies the disclosure provisions of fin no .
45 , guarantor 2019s accounting and disclosure requirements for guarantees , including guarantees of indebtedness of others , and interpretation of fasb statements no .
5 , 57 and 107 and rescission of fasb interpretation no . 34 ( fin no . 45 ) to its agreements that contain guarantee or indemnification clauses .
these disclosure provisions expand those required by sfas no . 5 , accounting for contingencies , by requiring that guarantors disclose certain types of guarantees , even if the likelihood of requiring the guarantor 2019s performance is remote .
in addition to product warranties , the following is a description of arrangements in which the company is a guarantor .
indemnifications 2014in many sales transactions , the company indemnifies customers against possible claims of patent infringement caused by the company 2019s products .
...
facilities leases 2014as of march 31 , 2008 , the company had entered into leases for its facilities , including its primary operating facility in danvers , massachusetts with terms through fiscal 2010 .
...
total rent expense under these leases , included in the accompanying consolidated statements of operations approximated $ 2.2 million , $ 1.6 million , and $ 1.3 million for the fiscal years ended march 31 , 2008 , 2007 and 2006 , respectively .
...
future minimum lease payments under all significant non-cancelable operating leases as of march 31 , 2008 are approximately as follows : fiscal year ending march 31 , operating leases ( in $ 000 2019s ) .
|fiscal year ending march 31,|operating leases ( in $ 000 2019s )|
|-|-|
|2009|2544|
|2010|2220|
|2011|1287|
|2012|973|
|2013|730|
|thereafter|2014|
|total future minimum lease payments|$ 7754|
"""

def extract_rent_expenses(text: str):
    """Find the three rent expense values expressed in millions and return their float list."""
    # Look for pattern like $ 2.2 million , $ 1.6 million , and $ 1.3 million
    pattern = re.compile(r"\$\s*([0-9]+(?:\.[0-9]+)?)\s*million", re.IGNORECASE)
    rents = [float(m) for m in pattern.findall(text)]
    # We expect at least the three we need; take the first three occurrences.
    if len(rents) < 3:
        raise ValueError("Could not find rent expense values in scenario.")
    return rents[:3]

def extract_future_minimum(text: str):
    """Extract total future minimum lease payments expressed in thousands and convert to millions."""
    # Search table row 'total future minimum lease payments' and capture the number that follows
    # Accept formats like |total future minimum lease payments|$ 7754|
    match = re.search(r"total future minimum lease payments[^0-9$]*\$?\s*([0-9,]+)", text, re.IGNORECASE)
    if not match:
        raise ValueError("Could not find total future minimum lease payments.")
    number_thousands = float(match.group(1).replace(',', ''))
    # Convert thousands to millions
    return number_thousands / 1000.0

def compute_percentage(rents_millions, future_min_millions):
    total_rent = sum(rents_millions)
    percentage = round((total_rent / future_min_millions) * 100)
    return f"{percentage}%"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file where answer will be stored")
    args = parser.parse_args()

    rents = extract_rent_expenses(SCENARIO)
    future_min = extract_future_minimum(SCENARIO)
    answer = compute_percentage(rents, future_min)

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
