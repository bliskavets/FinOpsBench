import re, argparse, json, sys, textwrap

def extract_restricted_shares_variation(text: str) -> float:
    # regex to capture pattern describing excluded restricted shares for years 2016 and 2015
    # we look for something like "for the years ended december 31 , 2016 and 2015 , respectively , 4.5 million and 5.3 million shares of restricted stock"
    pattern = re.compile(r"2016 and 2015 , respectively ,\s*([\d\.]+)\s*million\s*and\s*([\d\.]+)\s*million\s*shares of restricted stock", re.IGNORECASE)
    m = pattern.search(text)
    if not m:
        raise ValueError("Could not locate the restricted shares amounts in the text.")
    val_2016 = float(m.group(1))
    val_2015 = float(m.group(2))
    return round(abs(val_2015 - val_2016), 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Scenario description hard-coded because at this step we are allowed to rely on it directly.
    scenario_description = textwrap.dedent("""
    shares underlying the excluded stock options , sars , restricted stock and units and performance units and stock that were anti-dilutive .
    shares underlying the excluded stock options and sars totaled 10.3 million , 10.2 million and 0.7 million for the years ended december 31 , 2016 , 2015 and 2014 , respectively .
    for the years ended december 31 , 2016 and 2015 , respectively , 4.5 million and 5.3 million shares of restricted stock and restricted stock units and performance units and performance stock were excluded .
    10 .
    supplemental cash flow information net cash paid for interest and income taxes was as follows for the years ended december 31 , 2016 , 2015 and 2014 ( in thousands ) : .
    """)

    variation = extract_restricted_shares_variation(scenario_description)
    answer = str(variation)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()