import argparse, re, json, textwrap, sys, os

def extract_numbers(text):
    # Regex to capture three dollar amounts in millions following the phrase
    pattern = re.compile(r"contingent rent expense of \$\s*([\d\.]+)\s*million\s*,\s*\$\s*([\d\.]+)\s*million\s*and\s*\$\s*([\d\.]+)", re.IGNORECASE)
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not locate contingent rent expense figures in text")
    # According to the sentence, the order is 2011, 2010, 2009 respectively
    amt_2011 = float(match.group(1))
    amt_2010 = float(match.group(2))
    # amt_2009 = float(match.group(3))  # not needed for this question
    return amt_2010, amt_2011


def compute_percentage_increase(old, new):
    if old == 0:
        raise ZeroDivisionError("Old value is zero, cannot compute percentage increase")
    return (new - old) / old * 100.0


def get_scenario_text():
    """Hard-coded scenario description used just for initial solution generation."""
    return textwrap.dedent(
        """
        operating lease agreements .
        included in these amounts was contingent rent expense of $ 3.6 million , $ 2.0 million and $ 0.6 million for the years ended december 31 , 2011 , 2010 and 2009 , respectively .
        the operating lease obligations included above do not include any contingent rent .
        sponsorships and other marketing commitments within the normal course of business , the company enters into contractual commitments in order to promote the company 2019s brand and products .
        these commitments include sponsorship agreements with teams and athletes on the collegiate and professional levels , official supplier agreements , athletic event sponsorships and other marketing commitments .
        the following is a schedule of the company 2019s future minimum payments under its sponsorship and other marketing agreements as of december 31 , 2011 : ( in thousands ) .
        """
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    scenario_text = get_scenario_text()
    amt_2010, amt_2011 = extract_numbers(scenario_text)
    pct = compute_percentage_increase(amt_2010, amt_2011)
    # Round percentage to whole number if it is effectively an integer
    if abs(pct - round(pct)) < 1e-6:
        pct_str = f"{int(round(pct))}%"
    else:
        pct_str = f"{pct:.2f}%"

    # Write answer
    os.makedirs(os.path.dirname(args.output), exist_ok=True) if os.path.dirname(args.output) else None
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(pct_str)


if __name__ == "__main__":
    main()
