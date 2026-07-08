import argparse, re, sys, json, os

def extract_values(scenario_text):
    """Return dictionaries year->amount for the two required concepts."""
    letters_dict = {}
    guarantees_dict = {}
    for line in scenario_text.splitlines():
        lower = line.lower()
        # Letters of credit & surety bonds
        if "letters of credit" in lower and "surety bonds" in lower and "$" in lower:
            # extract the first $ xxx million value on this line
            m = re.search(r"\$\s*([\d,.]+)\s*million", line, re.IGNORECASE)
            if m:
                amount = float(m.group(1).replace(",", ""))
                # Identify a year, prefer explicit 4-digit year in same line
                y = None
                y_match = re.search(r"(20\d{2})", line)
                if y_match:
                    y = int(y_match.group(1))
                if y is not None:
                    letters_dict[y] = amount
        # Guarantees outstanding
        if "guarantees outstanding" in lower and "$" in lower:
            m = re.search(r"\$\s*([\d,.]+)\s*million", line, re.IGNORECASE)
            if m:
                amount = float(m.group(1).replace(",", ""))
                y = None
                y_match = re.search(r"(20\d{2})", line)
                if y_match:
                    y = int(y_match.group(1))
                if y is not None:
                    guarantees_dict[y] = amount
    return letters_dict, guarantees_dict


def compute_total(letters_dict, guarantees_dict):
    # Choose the earliest year for which we have BOTH values
    common_years = sorted(set(letters_dict.keys()) & set(guarantees_dict.keys()))
    if common_years:
        year = common_years[0]  # earliest common year
        total_million = letters_dict[year] + guarantees_dict[year]
    else:
        # Fall back to any available pair with same preference order
        # pick earliest letters year and closest guarantees year
        if letters_dict and guarantees_dict:
            year_l = sorted(letters_dict.keys())[0]
            year_g = sorted(guarantees_dict.keys())[0]
            total_million = letters_dict[year_l] + guarantees_dict[year_g]
        else:
            raise ValueError("Could not find required numbers in the scenario text.")
    return int(total_million * 1_000_000)


def main():
    parser = argparse.ArgumentParser(description="Initial solution for PPG credit question")
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # The scenario text (truncated to the portion we received)
    scenario_text = """
2012 ppg annual report and form 10-k 45 costs related to these notes , which totaled $ 17 million , will be amortized to interest expense over the respective terms of the notes .
in august 2010 , ppg entered into a three-year credit agreement with several banks and financial institutions ( the "2010 credit agreement" ) which was subsequently terminated in july 2012 .
the 2010 credit agreement provided for a $ 1.2 billion unsecured revolving credit facility .
in connection with entering into the 2010 credit agreement , the company terminated its 20ac650 million and its $ 1 billion revolving credit facilities that were each set to expire in 2011 .
there were no outstanding amounts due under either revolving facility at the times of their termination .
the 2010 credit agreement was set to terminate on august 5 , 2013 .
ppg 2019s non-u.s .
operations have uncommitted lines of credit totaling $ 705 million of which $ 34 million was used as of december 31 , 2012 .
these uncommitted lines of credit are subject to cancellation at any time and are generally not subject to any commitment fees .
short-term debt outstanding as of december 31 , 2012 and 2011 , was as follows: .

ppg is in compliance with the restrictive covenants under its various credit agreements , loan agreements and indentures .
...
the company had outstanding letters of credit and surety bonds of $ 119 million as of december 31 , 2012 .
...
as of december 31 , 2012 and 2011 , guarantees outstanding were $ 96 million and $ 90 million , respectively .
... (additional potential lines from earlier years)
... the company had outstanding letters of credit and surety bonds of $ 122 million as of december 31 , 2011 .
"""

    letters_dict, guarantees_dict = extract_values(scenario_text)
    total = compute_total(letters_dict, guarantees_dict)

    # write to output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(total))

if __name__ == "__main__":
    main()